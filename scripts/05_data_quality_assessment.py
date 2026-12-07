# %%
import pandas as pd

# %%
df = pd.read_csv('ord_jan2026_integrated.csv')

# %%
df

# %%
print(list(df.columns))

# %%
df["DEP_DELAY"].isna().sum()

# %%
df["CANCELLED"].value_counts()

# %%
df["poor_weather"].value_counts()

# %%
df[(df["CANCELLED"] == 1.0) & (df["DEP_DELAY"].notnull())]

# %%
df_weather = df[df.obs_time.isna()]
df_weather

# %%
df["OP_UNIQUE_CARRIER"].value_counts()

# %%
df["CRS_DEP_TIME"].describe()

# %%
df["FL_DATE"]


