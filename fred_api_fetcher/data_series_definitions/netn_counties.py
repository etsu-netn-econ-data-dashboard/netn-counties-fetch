from enum import Enum

# Data source definitions for the 8 Northeast Tennessee counties of interest.


# Official county names
class Names(Enum):
    CARTER = "Carter"
    GREENE = "Greene"
    HANCOCK = "Hancock"
    HAWKINS = "Hawkins"
    JOHNSON = "Johnson"
    SULLIVAN = "Sullivan"
    UNICOI = "Unicoi"
    WASHINGTON = "Washington"


dataseries = {
    "Unemployment Rate (%)": {
        Names.CARTER: "TNCART0URN",
        Names.GREENE: "TNGREE5URN",
        Names.HANCOCK: "TNHANC7URN",
        Names.HAWKINS: "TNHAWK3URN",
        Names.JOHNSON: "TNJOHN1URN",
        Names.SULLIVAN: "TNSULL0URN",
        Names.UNICOI: "TNUNIC1URN",
        Names.WASHINGTON: "TNWASH0URN",
    },

    "Unemployment": {
        Names.CARTER: "LAUCN470190000000004",
        Names.GREENE: "LAUCN470590000000004",
        Names.HANCOCK: "LAUCN470670000000004",
        Names.HAWKINS: "LAUCN470730000000004",
        Names.JOHNSON: "LAUCN470910000000004",
        Names.SULLIVAN: "LAUCN471630000000004",
        Names.UNICOI: "LAUCN471710000000004",
        Names.WASHINGTON: "LAUCN471790000000004",
    },

    "Employment": {
        Names.CARTER: "LAUCN470190000000005",
        Names.GREENE: "LAUCN470590000000005",
        Names.HANCOCK: "LAUCN470670000000005",
        Names.HAWKINS: "LAUCN470730000000005",
        Names.JOHNSON: "LAUCN470910000000005",
        Names.SULLIVAN: "LAUCN471630000000005",
        Names.UNICOI: "LAUCN471710000000005",
        Names.WASHINGTON: "LAUCN471790000000005",
    },

    "Labor Force": {
        Names.CARTER: "TNCART0LFN",
        Names.GREENE: "TNGREE5LFN",
        Names.HANCOCK: "TNHANC7LFN",
        Names.HAWKINS: "TNHAWK3LFN",
        Names.JOHNSON: "TNJOHN1LFN",
        Names.SULLIVAN: "TNSULL0LFN",
        Names.UNICOI: "TNUNIC1LFN",
        Names.WASHINGTON: "TNWASH0LFN",
    },
}
