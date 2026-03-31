
import os
import requests
import pandas as pd
from dotenv import load_dotenv
from functools import reduce

load_dotenv()


class Fetcher:
    def __init__(self, series_endpoint=None, api_key=None):
        if series_endpoint is None:
            self.series_endpoint = os.getenv('FRED_BASE_REQUEST_URL') + os.getenv('FRED_OBSERVATIONS_ENDPOINT')
        else:
            self.series_endpoint = series_endpoint

        if api_key is None: self.api_key = os.getenv('FRED_API_KEY')
        else: self.api_key = api_key


    def fetch_fred_series(self, series_name, series_dict, observation_start, observation_end, region_type='County',
                        timeseries_freq='m', units=None):

        """
        Pass a dictionary of K,V pairs where each key is a name for
        the series (I use county name) and each value is the series ID
        as a string. Optional arguments:
            - series_name (Name that the value column will assume, e.g., "Labor Force")
            - series_dict (A dictionary of names and their corresponding series IDs)
            - observation_start (Start date in the form yyyy-mm-dd)
            - observation_end (End date in the form yyyy-mm-dd)
            - region type (The type of region each dataframe will represent, e.g., "City", "County", "MSA")
            - timeseries_freq (timeseries frequency: options at fred.stlouisfed.org/docs/api/fred/series_observations.html#frequency)
            - units (None by default: options at fred.stlouisfed.org/docs/api/fred/series_observations.html#units)
        """

        fetched_data = {}
        response_statuses = {}

        for series in series_dict.items():
            """
            timeseries_freq options:

            d  = Daily
            W  = weekly
            bW = Biweekly
            m  = Monthly (default if unspecified)
            q  = quarterly
            sa = Semianual
            a  = Anual
            """
            params = {
                    'series_id': series[1],
                    'api_key': self.api_key,
                    'file_type': 'json',
                    'observation_start': observation_start,
                    'observation_end': observation_end,
                    'freqency': timeseries_freq,
                    'aggregation_method': 'eop'
                }
            if units is not None: params['units'] = units

            print(f"\n> Requesting {series_name}...")
            resp = requests.get(self.series_endpoint, params=params)
            if resp.status_code == 200:
                observations = resp.json()['observations']
                if not observations:
                    print(f"> {series_name}: no new observations returned (data not yet released)")
                    fetched_data[series[0]] = pd.DataFrame()
                    response_statuses[series[0]] = 200
                    continue
                observations_df = pd.DataFrame(observations)
                observations_df['date'] = pd.to_datetime(observations_df['date'])
                observations_df['simple_date'] = (observations_df['date'].dt.strftime('%m/%d/%Y'))
                observations_df.insert(1, region_type, series[0].value)
                observations_df.drop(columns=['realtime_start', 'realtime_end'], inplace=True)
                observations_df.rename(columns={'value': series_name}, inplace=True)
                observations_df[series_name] = pd.to_numeric(observations_df[series_name], errors='coerce')
                fetched_data[series[0]] = observations_df
                response_statuses[series[0]] = 200
                print(f"> {series_name} preview: ")
                print(observations_df.head(2))
            else:
                print(f"GOT ERROR RESPONSE FOR SERIES {series_name} - {resp}")
                fetched_data[series[0]] = pd.DataFrame()
                response_statuses[series[0]] = resp.status_code

        return fetched_data, response_statuses


    def concat_dataframes(self, fetched_data_dict, axis=0, join='outer'):
        non_empty = [df for df in fetched_data_dict.values() if not df.empty]
        if not non_empty:
            return pd.DataFrame()
        df_concat = pd.concat(non_empty, axis=axis, join=join)

        # Remove data points with unique dates (dates should repeat because multiple regions combined)
        merged_df = df_concat[df_concat.duplicated(subset=['date'], keep=False)]
        merged_df.drop_duplicates(inplace=True)
        return merged_df


    def merge_dataframes(self, fetched_data_dict):
        dataframes = list(fetched_data_dict.values())
        merged_df = dataframes[0]

        # Iteratively merge the remaining dataframes
        for df in dataframes[1:]:
            merged_df = merged_df.merge(df, on=["County", "date", "simple_date"], how='outer')

        # Drop duplicate columns (if any)
        merged_df = merged_df.loc[:, ~merged_df.columns.duplicated()]

        # Remove data points with unique dates (dates should repeat because multiple regions combined)
        merged_df = merged_df[merged_df.duplicated(subset=['date'], keep=False)]
        merged_df.drop_duplicates(inplace=True)

        return merged_df


    ## Helpful comments at https://stackoverflow.com/questions/25057835/get-the-mean-across-multiple-pandas-dataframes
    def construct_dataframes_average_df(self, fetched_data_dict):
        df_concat = pd.concat(fetched_data_dict.values())
        mean = df_concat['value'].groupby(['date_numeric']).mean()
        avg_df = pd.DataFrame(mean)
        avg_df.insert(0, 'date', avg_df.index.astype(str))
        avg_df['date'] = avg_df['date'].apply(lambda x: f"{x[:4]}-{x[4:6]}-{x[6:]}")
        avg_df['date'] = pd.to_datetime(avg_df['date'])
        avg_df.sort_values(by='date')
        return avg_df


    def construct_dataframes_aggregate_df(self, fetched_data_dict):
        df_concat = pd.concat(fetched_data_dict.values())
        total = df_concat.groupby(['date_numeric'])['value'].sum()
        total_df = pd.DataFrame(total)
        total_df.insert(0, 'date', total_df.index.astype(str))
        total_df['date'] = total_df['date'].apply(lambda x: f"{x[:4]}-{x[4:6]}-{x[6:]}")
        total_df['date'] = pd.to_datetime(total_df['date'])
        total_df.sort_values(by='date')
        return total_df