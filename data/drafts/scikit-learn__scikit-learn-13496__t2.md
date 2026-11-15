```python
def _init_isolation_forest_legacy(obj,
                                 n_estimators=100,
                                 max_samples="auto",
                                 contamination="legacy",
                                 max_features=1.0,
                                 bootstrap=False,
                                 n_jobs=None,
                                 behaviour='old',
                                 random_state=None,
                                 verbose=0):
    """Deprecated. Use IsolationForest.__init__ instead."""
    super().__init__(
        base_estimator=ExtraTreeRegressor(
            max_features=1,
            splitter='random',
            random_state=random_state),
        # here above max_features has no links with self.max_features
        bootstrap=bootstrap,
        bootstrap_features=False,
        n_estimators=n_estimators,
        max_samples=max_samples,
        max_features=max_features,
        n_jobs=n_jobs,
        random_state=random_state,
        verbose=verbose)

    obj.behaviour = behaviour
    obj.contamination = contamination
```