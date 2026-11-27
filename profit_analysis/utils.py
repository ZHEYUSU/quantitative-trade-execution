import pandas as pd
import numpy as np


def market_label(symbol: pd.Series) -> pd.Series:
    """
    Market board
    """
    conditions = [
        symbol.str.startswith('00'),
        symbol.str.startswith('30'),
        symbol.str.startswith('60'),
        symbol.str.startswith('68'),
    ]
    choices = [
        'Shenzhen SME Board',
        'Shenzhen ChiNext',
        'Shanghai Main Board',
        'Shanghai STAR Market',
    ]        
    return np.select(conditions, choices, default='')


def pre_close_label(pre_close: pd.Series) -> pd.Series:
    """
    Previous day closing price range
    """
    conditions = [
        (pre_close > 0) & (pre_close <= 5),
        (pre_close > 5) & (pre_close <= 10),
        (pre_close > 10) & (pre_close <= 20),
        (pre_close > 20) & (pre_close <= 50),
        (pre_close > 50) & (pre_close <= 100),
        (pre_close > 100),
    ]
    choices = [
        '(0,5]',
        '(5,10]',
        '(10,20]',
        '(20,50]',
        '(50,100]',
        '(100,]',
    ]
    return np.select(conditions, choices, default='')


def code_trans(code: pd.Series) -> pd.Series:
    """
    Stock code conversion
    """
    code_trans_dict = {'XSHG':'SH','XSHE':'SZ'}
    codes_split = code.str.split('.', expand=True)
    codes_split[1] = codes_split[1].map(code_trans_dict)
    return codes_split[0] + '.' + codes_split[1]