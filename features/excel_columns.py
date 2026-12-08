import pandas as pd


def read_excel_columns(path):
    return [str(column) for column in pd.read_excel(path, nrows=0).columns]


def find_column(df, name):
    return next((column for column in df.columns if str(column) == name), None)