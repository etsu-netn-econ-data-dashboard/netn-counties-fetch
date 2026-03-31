import tkinter as tk
from tkinter import filedialog, messagebox, Button, Label, OptionMenu, StringVar
from tkinter import ttk
import pandas as pd
from datetime import datetime as dt
from datetime import timedelta
import webbrowser
import os
import re

from fred_api_fetcher.fetcher import Fetcher as FredFetcher
from fred_api_fetcher.data_series_definitions import netn_counties as fred_netn_counties
from dotenv import load_dotenv
from time import sleep


load_dotenv()

try:
    from ctypes import windll
    windll.shcore.SetProcessDpiAwareness(1)
except:
    pass


class DataLoader:
    def __init__(self):
        os.makedirs('data/powerbi_friendly_exports', exist_ok=True)
        self.fred_output_file_path = 'data/' + os.getenv('FRED_EXCEL_FILE_NAME')
        self.tn_monthly_tax_output_file_path = 'data/' + os.getenv('TN_DEPT_REVENUE_MONTHLY_TAX_EXCEL_FILE_NAME')
        self.final_output_file_path = 'data/powerbi_friendly_exports/' + os.getenv('FINAL_OUTPUT_FILENAME')

        self.fred_fetcher = FredFetcher()
        self.fred_series = fred_netn_counties.dataseries
        self.fred_names = [ enum.value for enum in fred_netn_counties.Names ]

        self.fred_preload_data_message = ""
        self.fred_series_statuses = {}
        self.fred_data = {}

        self.tn_monthly_tax_df = pd.DataFrame()
        self.tn_monthly_tax_preload_data_message = ""
        self.tn_monthly_tax_state_status = ""
        self.tn_monthly_tax_local_status = ""

        self.merged_sources_status = ""

        current_datetime = dt.now().replace(day=1)
        self.current_datetime = current_datetime - timedelta(days=1) # Set back to previous month

        print(f"CURRENT DATETIME = {self.current_datetime}")


    def _export_fred_merged_file_if_missing(self):
        if not os.path.exists(self.fred_output_file_path + '_Merged.xlsx'):
            # If the merged file doesn't exist and the origintal FRED data file exists,
            # go ahead and make the merged one
            if os.path.exists(self.fred_output_file_path + '.xlsx'):
                self.export_fred_dataframes_to_excel(merged_file_only=True)


    def preload_existing_fred_data(self):
        err = False
        filefound = True
        read_exception = False
        sheet_names = []
        if os.path.exists(self.fred_output_file_path + '.xlsx'):
            xl = pd.ExcelFile(self.fred_output_file_path + '.xlsx', engine='calamine')
            sheet_names = xl.sheet_names

            for name in self.fred_series.keys():
                if name in sheet_names:
                    try:
                        df = pd.read_excel(self.fred_output_file_path + '.xlsx', sheet_name=name)
                        df['date'] = pd.to_datetime(df['date'])
                        self.fred_data[name] = df
                        self.fred_series_statuses[name] = f"Matching sheet found - DataLoader will look for data not already stored"
                    except Exception as e:
                        print(e)
                        err = True
                        read_exception = True
                        break
                else:
                    err = True
                    self.fred_data[name] = pd.DataFrame() # Add new empty dataframe
                    self.fred_series_statuses[name] = f"No sheet name matches series name - DataLoader will fetch all new data for this series"
                    print(f"No sheet named {name}. Series missing or sheet name does not match series name")
                    self.fred_preload_data_loaded = True

            if read_exception:
               self.fred_preload_data_message = f"Unable to load {self.fred_output_file_path}.xlsx. Data format is invalid."
            elif err:
                self.fred_preload_data_message = "Finished loading FRED data - Some series missing"
            else:
                self.fred_preload_data_message = f"Finished loading FRED data - All series loaded from {self.fred_output_file_path}.xlsx"
        else:
            for name in self.fred_series.keys():
                self.fred_preload_data_message = f"No FRED data to preload - {self.fred_output_file_path}.xlsx doesn't exist"
                self.fred_series_statuses[name] = f"DataLoader will fetch all new data for this series"
                self.fred_data[name] = pd.DataFrame() # Add new empty dataframe
            print(f"No data to preload because {self.fred_output_file_path}.xlsx has not yet been created")
            filefound = False

        self._export_fred_merged_file_if_missing()

        return err, filefound


    def preload_existing_tn_monthly_tax_data(self):
        err = False
        filefound = True
        if os.path.exists(self.tn_monthly_tax_output_file_path + '.xlsx'):
            try:
                self.tn_monthly_tax_df = pd.read_excel(self.tn_monthly_tax_output_file_path + '.xlsx')

                self.tn_monthly_tax_df['County'] = self.tn_monthly_tax_df['County'].astype(str)
                self.tn_monthly_tax_df['simple_date'] = self.tn_monthly_tax_df['simple_date'].astype(str)

                self.tn_monthly_tax_df['County'].apply(lambda x: x.strip())
                self.tn_monthly_tax_df['simple_date'].apply(lambda x: x.strip())


                all_tax_fields_loaded = True

                self.tn_monthly_tax_preload_data_message = "Finished loading TN Monthly Tax data - Some variables missing"

                if "State Sales Tax Collections" in self.tn_monthly_tax_df.columns:
                    self.tn_monthly_tax_state_status = f"'State Sales Tax Collections' column found - Most recent: {self.tn_monthly_tax_df.simple_date.max()}"
                else:
                    all_tax_fields_loaded = False
                    err = True

                if "Local Sales Tax Collections" in self.tn_monthly_tax_df.columns:
                    self.tn_monthly_tax_local_status = f"'State Local Tax Collections' column found - Most recent: {self.tn_monthly_tax_df.simple_date.max()}"
                else:
                    all_tax_fields_loaded = False
                    err = True

                if all_tax_fields_loaded: self.tn_monthly_tax_preload_data_message = f"Finished loading TN Monthly Tax data - Loaded from {self.tn_monthly_tax_output_file_path}.xlsx"
                else: self.tn_monthly_tax_preload_data_message = f"Finished loading TN Monthly Tax data - This file cannot be used with missing variables"
            except Exception as e:
                print(e)
                err = True
                self.tn_monthly_tax_preload_data_message = f"Unable to load {self.tn_monthly_tax_output_file_path}.xlsx. {str(e)[:60]}"
        else:
            self.tn_monthly_tax_preload_data_message = f"No TN Monthly Tax data to preload - {self.tn_monthly_tax_output_file_path}.xlsx doesn't exist"
            self.tn_monthly_tax_state_status = "None"
            self.tn_monthly_tax_local_status = "None"
            print(f"No data to preload because {self.tn_monthly_tax_output_file_path}.xlsx has not yet been created")
            filefound = False
        return err, filefound


    # Filter for failures
    def check_series_response_statuses(self, series_name, response_statuses):
        load_series_success = True
        failed_regions = []
        for k,v in response_statuses.items():
            if not v == 200:
                load_series_success = False
                failed_regions.append(f"{k} (http {v})")
        if load_series_success:
            print(self.fred_data)
            min_dt = self.fred_data[series_name]['date'].min()
            max_dt = self.fred_data[series_name]['date'].max()
            self.fred_series_statuses[series_name] = f"Loaded from {min_dt.strftime('%m/%Y')} to {max_dt.strftime('%m/%Y')}"
        else:
            self.fred_series_statuses[series_name] = f"Load failed for regions: {', '.join(failed_regions)}"

    def fetch_all_fred_data(self, start_year):
        observation_start = f"{start_year}-01-01"
        observation_end = self.current_datetime.strftime("%Y-%m") + "-01" # Set to first day of month
        observation_start_dt = dt.strptime(observation_start, "%Y-%m-%d")

        for series_name, series_dict in self.fred_series.items():
            # Preserve stored data that predates the start year; re-fetch everything from start year onward
            series_df = self.fred_data[series_name]
            pre_existing_df = series_df[series_df['date'] < observation_start_dt] if series_df.size > 0 else pd.DataFrame()

            print(f"\nFetching data for {series_name} from {observation_start_dt.strftime('%m/%Y')} to now..\n", end='-'*15)
            county_dataframes, response_statuses = self.fred_fetcher.fetch_fred_series(
                                                                        series_name,
                                                                        series_dict,
                                                                        observation_start,
                                                                        observation_end
                                                                    )
            fetched_df = self.fred_fetcher.concat_dataframes(county_dataframes)

            if pre_existing_df.size > 0 and fetched_df.size > 0:
                self.fred_data[series_name] = pd.concat([pre_existing_df, fetched_df])
            elif fetched_df.size > 0:
                self.fred_data[series_name] = fetched_df
            else:
                self.fred_data[series_name] = pre_existing_df

            self.check_series_response_statuses(series_name, response_statuses)
            sleep(.1) # Sleep to prevent too many API requests
            self.fred_data[series_name].drop_duplicates(inplace=True)
        print("Done fetching!")

        self.export_fred_dataframes_to_excel()
        return True

    def export_fred_dataframes_to_excel(self, merged_file_only=False):
        all_vars_df = self.fred_fetcher.merge_dataframes(self.fred_data)
        
        # Reorder:
        all_vars_df = all_vars_df[['County', 'date', 'simple_date'] + list(self.fred_series.keys())]
        with pd.ExcelWriter(
                self.fred_output_file_path + '_Merged.xlsx',
                engine='xlsxwriter',
                engine_kwargs={"options": {"nan_inf_to_errors": True}}
            ) as writer:
                all_vars_df.to_excel(writer, index=False)

        if not merged_file_only:
            with pd.ExcelWriter(
                self.fred_output_file_path + '.xlsx',
                engine='xlsxwriter',
                engine_kwargs={"options": {"nan_inf_to_errors": True}}
            ) as writer:
                for sheet_name, df in self.fred_data.items():
                    df['simple_date'] = (df['date'].dt.strftime('%m/%d/%Y'))
                    df.to_excel(writer, sheet_name=sheet_name, index=False)


    def export_tn_monthly_taxes_dataframe_to_excel(self):
        with pd.ExcelWriter(
            self.tn_monthly_tax_output_file_path + '.xlsx',
            engine='xlsxwriter',
            engine_kwargs={"options": {"nan_inf_to_errors": True}}
        ) as writer:
            self.tn_monthly_tax_df.to_excel(writer, index=False)


    def _pivot_tn_taxes_dataframe(self, df, start_year):
        pivot_df = df.pivot_table(index=['County', 'simple_date'],
                          columns='Type',
                          values='value').reset_index()

        # Flatten the columns
        pivot_df.columns.name = None
        pivot_df.columns = ['County', 'simple_date', 'Local Sales Tax Collections', 'State Sales Tax Collections']

        # Reorder the dataframe
        pivot_df = pivot_df[['County', 'simple_date', 'State Sales Tax Collections', 'Local Sales Tax Collections']]
        pivot_df.insert(1, 'date', pivot_df.simple_date.astype(str))
        pivot_df['date'] = pd.to_datetime(pivot_df['date'])
        pivot_df = pivot_df[ pivot_df['date'] >= dt.strptime(f"01/01/{start_year}", "%m/%d/%Y") ]
        pivot_df.drop(['date'], axis=1, inplace=True)

        return pivot_df


    def transform_tn_monthly_taxes_data(self, imported_filepath, start_year):
        dfc = pd.read_csv(imported_filepath, sep='\t', encoding='utf-16')
        dfc = dfc.rename(columns={dfc.columns[0]: 'County', dfc.columns[1]: 'Type'})

        # Create dates and replace date columns
        # Build new column names FIRST (before dropping row 0), since month names live there
        new_columns = []
        year_name_regex = re.compile(r"\d\d\d\d.*\d?")
        months_map = {
            'Jan': '01', 'Feb': '02', 'Mar': '03',
            'Apr': '04', 'May': '05', 'Jun': '06',
            'Jul': '07', 'Aug': '08', 'Sep': '09',
            'Oct': '10', 'Nov': '11', 'Dec': '12'}
        for col in dfc.columns:
            if re.match(year_name_regex, col):
                year = col.split('.')[0]
                month = months_map[dfc[col][0]]
                new_columns.append(f"{month}/01/{year}")
            else:
                new_columns.append(col)
        dfc.columns = new_columns

        # NOW drop row 0 (the month-name row) and reset index
        dfc = dfc.drop(index=0).reset_index(drop=True)

        # NOW it is safe to clean strings
        # Ensure correct data type, strip whitespace
        dfc['County'] = dfc['County'].astype(str)
        dfc['Type'] = dfc['Type'].astype(str)

        dfc['County'] = dfc['County'].apply(lambda x: x.strip())
        dfc['Type'] = dfc['Type'].apply(lambda x: x.strip())

        # Drop duplicates if there are any
        dfc.drop_duplicates(inplace=True)

        # Melt
        dfc = dfc.melt(id_vars=['County', 'Type'], var_name='simple_date', value_name='value')

        # Filter relevant types
        dfc = dfc[dfc['Type'].isin(['State Sales', 'Local Sales'])].copy()

        # Remap type names
        dfc['Type'] = dfc['Type'].replace({
            'State Sales': 'State Sales Tax Collections',
            'Local Sales': 'Local Sales Tax Collections'
        })

        # Negative values represented as (737644).
        # Replace parentheses with minus sign, so number can be converted to float:
        dfc['value'] = dfc['value'].astype('str')
        dfc['value'] = (
            dfc['value']
            .replace(r'[\$,]', '', regex=True)
            .replace(r'^\((\d+)\)$', r'-\1', regex=True)
        )

        # Clean values
        dfc['value'] = dfc['value'].str.replace(r'[\$,]', '', regex=True).astype(float)

        self.tn_monthly_tax_df = self._pivot_tn_taxes_dataframe(dfc, start_year)
        print(self.tn_monthly_tax_df.head(10))
        self.export_tn_monthly_taxes_dataframe_to_excel()
        self.tn_monthly_tax_state_status = f"'State Sales Tax Collections' loaded - Most recent: {self.tn_monthly_tax_df.simple_date.max()}"
        self.tn_monthly_tax_local_status = f"'State Local Tax Collections' loaded - Most recent: {self.tn_monthly_tax_df.simple_date.max()}"
        return False, "Finished transforming TN Monthly Taxes data - ready to merge with FRED data!"

    def merge_sources(self):
        try:
            # Create the dataframes
            df1 = pd.read_excel(self.fred_output_file_path + '_Merged.xlsx')
            df2 = self.tn_monthly_tax_df.copy(deep=True)

            # Ensure the merge fields are same type
            df1['County'] = df1['County'].astype(str)
            df2['County'] = df2['County'].astype(str)

            # Ensure the merge fields match (no whitespace)
            df1['County'] = df1['County'].apply(lambda x: x.strip())
            df2['County'] = df2['County'].apply(lambda x: x.strip())

            # Merge the dataframes
            merged_df = df1.merge(df2, on=["County", "simple_date"], how='left')
            # Remove data points with unique dates (dates should repeat because multiple regions combined)
            merged_df = merged_df[merged_df.duplicated(subset=['date'], keep=False)]
            merged_df.drop_duplicates(inplace=True)
            # Export the merged data
            with pd.ExcelWriter(
                self.final_output_file_path + '.xlsx',
                engine='xlsxwriter',
                engine_kwargs={"options": {"nan_inf_to_errors": True}}
            ) as writer:
                merged_df.to_excel(writer, index=False)
            self.merged_sources_status = f"Sources merged to {self.final_output_file_path}.xlsx !"
            return False
        except Exception as e:
            self.merged_sources_status = f"Error merging: {str(e)[:65]}"
            return True


class DataLoaderGUI(tk.Tk):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.title("NETN Power BI Data Loader")

        self.start_year='2019'
        self.dataloader = DataLoader()
        self.variables = {}

        self.fred_data_ready_for_merge = False
        self.tn_monthly_tax_data_ready_for_merge = False

        self.customize_look_and_feel()
        self.add_labels_and_components()
        self.update()
        self.preload_datafiles()
        self.mainloop()


    def launch_tn_monthly_tax_link(self):
        webbrowser.open_new("https://www.tn.gov/revenue/tax-resources/tax-collections-information/tax-collections-dashboards/monthly-tax-collection-by-county.html")


    def preload_datafiles(self):
        # Load transformed (previously processed) FRED data derived from series on the FRED API (from the Bureau of Labor & Stats, mainly)
        err, filefound = self.dataloader.preload_existing_fred_data()
        if not filefound:
            self.set_fred_status(self.dataloader.fred_preload_data_message, color='yellow')
        elif err:
            self.set_fred_status(self.dataloader.fred_preload_data_message, color='red')
        else:
            self.fred_data_ready_for_merge = True
            self.set_fred_status(self.dataloader.fred_preload_data_message, color='green')

        for series_name, status in self.dataloader.fred_series_statuses.items():
            self.set_variable_status(series_name, status)
            self.update()

        # Load transformed (previously processed) Monthly Tax collections data derived from TN Dept of Revenue
        err, filefound = self.dataloader.preload_existing_tn_monthly_tax_data()
        if not filefound:
            self.set_tn_dept_revenue_tax_status(self.dataloader.tn_monthly_tax_preload_data_message, color='yellow')
        elif err:
            self.set_tn_dept_revenue_tax_status(self.dataloader.tn_monthly_tax_preload_data_message, color='red')
        else:
            self.tn_monthly_tax_data_ready_for_merge = True
            self.set_tn_dept_revenue_tax_status(self.dataloader.tn_monthly_tax_preload_data_message, color='green')

        self.set_variable_status("State Sales Tax Collections", self.dataloader.tn_monthly_tax_state_status)
        self.set_variable_status("Local Sales Tax Collections", self.dataloader.tn_monthly_tax_local_status)

        self.check_merge_operation_ready()
        self.update()


    def load_fred_data(self):
        self.set_fred_status("Downloading latest data for FRED variables...", True)
        self.update()
        sleep(.1)
        complete = self.dataloader.fetch_all_fred_data(start_year=self.start_year)
        if complete:
            for series_name, status in self.dataloader.fred_series_statuses.items():
                self.set_variable_status(series_name, status)
                self.update()

            self.set_fred_status("Finished downloading FRED data", False)
            self.fred_data_ready_for_merge = True
            self.check_merge_operation_ready()
            self.update()


    def apply_start_year(self, val):
        self.start_year=val


    def import_and_transform_tn_monthly_taxes_file(self):
        file_path = filedialog.askopenfilename(title="Select TN Monthly Taxes CSV file", filetypes=[("Text files", "*.csv"), ("All files", "*.*")])
        if file_path:
            err, message = self.dataloader.transform_tn_monthly_taxes_data(file_path, start_year=self.start_year)
            if err:
                self.set_tn_dept_revenue_tax_status(message, color='red')
            else:
                self.set_tn_dept_revenue_tax_status(message, color='green')
                self.set_variable_status("State Sales Tax Collections", self.dataloader.tn_monthly_tax_state_status)
                self.set_variable_status("Local Sales Tax Collections", self.dataloader.tn_monthly_tax_local_status)
                self.tn_monthly_tax_data_ready_for_merge = True
                self.check_merge_operation_ready()
                self.update()


    def merge_sources(self):
        err = self.dataloader.merge_sources()
        if err: self.set_merge_status(self.dataloader.merged_sources_status, color='red')
        else: self.set_merge_status(self.dataloader.merged_sources_status, color='green')
        self.update()


    def check_merge_operation_ready(self):
        if self.fred_data_ready_for_merge and self.tn_monthly_tax_data_ready_for_merge:
            self.set_merge_status('Ready to merge!', color='green')
            self.merge_button['state'] = tk.NORMAL
        else:
            self.set_merge_status('Merge disabled until both datasets are loaded', color='gray')
            self.merge_button['state'] = tk.DISABLED
        self.update()


    def set_merge_status(self, message, color):
        if color == 'red':
            self.merge_status_label.config(text=message, background="#ff8073")
        elif color == 'green':
            self.merge_status_label.config(text=message, background="#85d180")
        else: # Gray
            self.merge_status_label.config(text=message, background='#D9D9D9')


    def set_fred_status(self, message, color):
        if color == 'red':
            self.fred_status_label.config(text=message, background="#ff8073")
        elif color == 'green':
            self.fred_status_label.config(text=message, background="#85d180")
        else: # yellow
            self.fred_status_label.config(text=message, background="#fce1a2")


    def set_tn_dept_revenue_tax_status(self, message, color):
        if color == 'red':
            self.tn_dept_revenue_tax_status_label.config(text=message, background="#ff8073")
        elif color == 'green':
            self.tn_dept_revenue_tax_status_label.config(text=message, background="#85d180")
        else: # yellow
            self.tn_dept_revenue_tax_status_label.config(text=message, background="#fce1a2")


    def set_variable_status(self, series_name, message):
        self.variables[series_name].config(text=message)


    def customize_look_and_feel(self):
        self.default_font = 'Roboto'
        self.default_fontsize = '12'
        font_defaults = f"{self.default_font} {self.default_fontsize}"
        self.configure(background='#F9F9FA')
        self.option_add('*Font', font_defaults)
        self.option_add('*Label.Font', font_defaults)
        self.option_add('*Button.Font', font_defaults)
        s = ttk.Style()
        s.configure('Separator', background='#6e6e6e')


    def add_labels_and_components(self):
        def list_fred_variables():
            for i, series_name in enumerate(list(self.dataloader.fred_series.keys())):
                series_name_label = Label(self, text=series_name, background='#F9F9FA')
                status_label = Label(self, text='[                         ]')
                series_name_label.grid(row=i+6, sticky='w', padx=(10, 0), pady=(5,0)) # i+2 starts on row 2, since rows 0-5 are used
                status_label.grid(row=i+6, column=0, padx=(280,0))
                self.variables[series_name] = status_label

            return i+7

        title_label = Label(self, text='NETN Power BI Econ Dashboard Data Loader', anchor='center', font=(f"{self.default_font} 20"), background='#0c0633', foreground='#e8e8e8')
        title_label.grid(row=0, pady=(0, 2), sticky='ew')

        sep = ttk.Separator(self, orient='horizontal')
        sep.grid(row=1, sticky='ew')

        start_year_label = Label(self, text='Start year:', background='#F9F9FA')
        start_year_label.grid(row=2, padx=(480, 0))

        thisyear = dt.now().year
        years = [ str(i) for i in range(2019, thisyear) ]
        start_year_preset = StringVar()
        start_year_preset.set(str(thisyear-1))
        start_year_opt = OptionMenu(self, start_year_preset, *years, command=self.apply_start_year)
        start_year_opt.grid(row=2, column=0, sticky='e')

        fred_label = Label(self, text='1. FRED Variables', anchor='center', font=(f"{self.default_font} 15"), background='#170e4f', foreground='#e8e8e8')
        fred_label.grid(row=3, pady=(20, 2), sticky='ew')

        sep = ttk.Separator(self, orient='horizontal')
        sep.grid(row=4, sticky='ew')

        self.fred_status_label = Label(self, text='Preloading existing data...', background="#fce1a2", width=100)
        self.fred_status_label.grid(row=5, pady=(0, 5), sticky='ew')

        next_row = list_fred_variables()
        load_fred_button = Button(self, text='⚡ Load Latest FRED Data', command=self.load_fred_data, background='#fcba5b', width=30)
        load_fred_button.grid(row=next_row, pady=15)

        tn_dept_revenue_tax_label = Label(self, text='2. TN Monthly Tax Collection Variables', anchor='center', font=(f"{self.default_font} 15"), background='#170e4f', foreground='#e8e8e8')
        tn_dept_revenue_tax_label.grid(row=next_row+1, pady=(20, 2), sticky='ew')

        sep = ttk.Separator(self, orient='horizontal')
        sep.grid(row=next_row+2, sticky='ew')

        self.tn_dept_revenue_tax_status_label = Label(self, text='Preloading existing data...', background="#fce1a2", width=80)
        self.tn_dept_revenue_tax_status_label.grid(row=next_row+3, pady=(0, 5), sticky='ew')

        monthly_tax_link_button = Button(self, text="⎘ 1. Download CSV file from dashboard", command=self.launch_tn_monthly_tax_link)
        monthly_tax_link_button.grid(row=next_row+4, padx=(10,0), sticky='w')

        import_button = Button(self, text="⍈ 2. Import TN Monthly Tax File", command=self.import_and_transform_tn_monthly_taxes_file, background='#86c7fc', width=30)
        import_button.grid(row=next_row+4, pady=15, column=0)

        tax_name_label = Label(self, text="State Sales Tax Collections", background='#F9F9FA')
        status_label = Label(self, text='[                         ]')
        tax_name_label.grid(row=next_row+5, sticky='w', padx=(10, 0),  pady=(5,0)) # i+2 starts on row 2, since rows 0-5 are used
        status_label.grid(row=next_row+5, column=0, padx=(280,0))
        self.variables['State Sales Tax Collections'] = status_label

        tax_name_label = Label(self, text="Local Sales Tax Collections", background='#F9F9FA')
        status_label = Label(self, text='[                         ]')
        tax_name_label.grid(row=next_row+6, sticky='w', padx=(10, 0), pady=(5,0)) # i+2 starts on row 2, since rows 0-5 are used
        status_label.grid(row=next_row+6, column=0, padx=(280,0))
        self.variables['Local Sales Tax Collections'] = status_label

        merge_label = Label(self, text='3. Merge Sources to a Single File for Power BI', anchor='center', font=(f"{self.default_font} 15"), background='#170e4f', foreground='#e8e8e8')
        merge_label.grid(row=next_row+7, pady=(20, 2), sticky='ew')

        sep = ttk.Separator(self, orient='horizontal')
        sep.grid(row=next_row+8, sticky='ew')

        self.merge_status_label = Label(self, text='Merge disabled until both data sets are loaded', background='#D9D9D9')
        self.merge_status_label.grid(row=next_row+9, pady=(0,5), sticky='ew')

        self.merge_button = Button(self, text="↹ Merge Sources!", command=self.merge_sources, background='#ff82a5', width=30)
        self.merge_button['state'] = tk.DISABLED

        self.merge_button.grid(row=next_row+10, pady=15)


if __name__ == '__main__':
    d = DataLoaderGUI()