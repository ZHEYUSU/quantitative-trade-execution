import pandas as pd


def code_trans(code: pd.Series) -> pd.Series:
    """
    Stock code conversion
    """
    code_trans_dict = {'XSHG':'SH','XSHE':'SZ'}
    codes_split = code.str.split('.', expand=True)
    codes_split[1] = codes_split[1].map(code_trans_dict)
    return codes_split[0] + '.' + codes_split[1]