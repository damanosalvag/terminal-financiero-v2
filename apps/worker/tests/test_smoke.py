def test_smoke():
    assert 1 + 1 == 2


def test_imports():
    import numpy as np
    import pandas as pd

    arr = np.array([1, 2, 3])
    df = pd.DataFrame({"a": [1, 2, 3]})

    assert len(arr) == 3
    assert len(df) == 3
