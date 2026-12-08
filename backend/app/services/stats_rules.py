import pandas as pd


def iqr_flags(values: pd.Series, k: float = 1.5) -> pd.Series:
    q1, q3 = values.quantile(0.25), values.quantile(0.75)
    spread = q3 - q1
    return (values < q1 - k * spread) | (values > q3 + k * spread)


def modified_z(values: pd.Series) -> pd.Series:
    median = values.median()
    mad = (values - median).abs().median()
    if mad == 0:
        return pd.Series(0.0, index=values.index)
    return 0.6745 * (values - median) / mad


def modified_z_flags(values: pd.Series, threshold: float = 3.5) -> pd.Series:
    return modified_z(values).abs() > threshold


def flags_by_group(df: pd.DataFrame, group: str, value: str, rule, min_group_size: int = 10, **kwargs) -> pd.Series:
    flags = pd.Series(False, index=df.index)
    for _, part in df.groupby(group):
        if len(part) >= min_group_size:
            flags.loc[part.index] = rule(part[value], **kwargs)
    return flags