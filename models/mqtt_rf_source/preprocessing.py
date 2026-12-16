"""Frozen preprocessing used by the MQTTset RF replication package."""
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

FEATURES = [
    'tcp.flags', 'tcp.time_delta', 'tcp.len', 'mqtt.conack.flags',
    'mqtt.conack.flags.reserved', 'mqtt.conack.flags.sp', 'mqtt.conack.val',
    'mqtt.conflag.cleansess', 'mqtt.conflag.passwd', 'mqtt.conflag.qos',
    'mqtt.conflag.reserved', 'mqtt.conflag.retain', 'mqtt.conflag.uname',
    'mqtt.conflag.willflag', 'mqtt.conflags', 'mqtt.dupflag', 'mqtt.hdrflags',
    'mqtt.kalive', 'mqtt.len', 'mqtt.msg', 'mqtt.msgid', 'mqtt.msgtype',
    'mqtt.proto_len', 'mqtt.protoname', 'mqtt.qos', 'mqtt.retain',
    'mqtt.sub.qos', 'mqtt.suback.qos', 'mqtt.ver', 'mqtt.willmsg',
    'mqtt.willmsg_len', 'mqtt.willtopic', 'mqtt.willtopic_len',
]

# The order is taken from the supplied rawparsing_normal.py.
SOURCES = [
    ('legitimate_1w.csv', 'legitimate'), ('slowite.csv', 'slowite'),
    ('malaria.csv', 'dos'), ('malformed.csv', 'malformed'),
    ('flood.csv', 'flood'), ('bruteforce.csv', 'bruteforce'),
]
CLASSES = ['bruteforce', 'dos', 'flood', 'legitimate', 'malformed', 'slowite']
SEED = 7


class FrozenCategoryEncoder(BaseEstimator, TransformerMixin):
    """Apply the saved global category vocabulary; never refit during prediction.

    Input is a pandas DataFrame with the 33 named features (extra fields ignored).
    For raw CSV input use read_csv(low_memory=False), then fillna(0), as in training.
    Unknown categories fail explicitly because the replicated baseline has no
    learned handling for them. No scaling or feature selection is performed.
    """

    def __init__(self, categories):
        self.categories = categories

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        if not isinstance(X, pd.DataFrame):
            raise TypeError('Pass a pandas DataFrame with named MQTTset features.')
        missing = set(FEATURES) - set(X.columns)
        if missing:
            raise ValueError(f'Missing features: {sorted(missing)}')
        result = np.empty((len(X), len(FEATURES)), dtype=np.float32)
        for j, name in enumerate(FEATURES):
            values = X[name]
            if isinstance(values.dtype, pd.CategoricalDtype):
                values = values.astype(object)
            values = values.fillna(0)
            codes = pd.Categorical(values, categories=self.categories[name]).codes
            if np.any(codes < 0):
                examples = values[np.asarray(codes) < 0].head(3).tolist()
                raise ValueError(f'Unseen category in {name}: {examples!r}')
            result[:, j] = codes
        return result


def global_categories(frames):
    """Match category ordering after concatenate -> astype('category').

    Per-file columns were compressed into categoricals only to save RAM.
    Numeric columns are promoted together before union, matching concatenation.
    For mixed numeric/text data, pandas supplies the same safe category ordering
    used by astype('category'). No string coercion of all values is introduced.
    """
    result = {}
    for name in FEATURES:
        values = pd.concat(
            [pd.Series(frame[name].cat.categories) for frame in frames],
            ignore_index=True,
        ).drop_duplicates()
        result[name] = pd.Categorical(values).categories
    return result
