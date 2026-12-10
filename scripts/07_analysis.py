# %%
import pandas as pd

# %%
df = pd.read_csv("data/integrated/ord_jan2026_integrated.csv")

# %%
df

# %%
print(list(df.columns))

# %%
df_delays = df[(df["DEP_DELAY"] >= 60) | (df["CANCELLED"] == 1.0)]
df_delays

# %%
df_delays["low_visibility"].value_counts()

# %%
696/len(df_delays)

# %%
df_delays["precip_any"].value_counts()

# %%
1574/len(df_delays)

# %%
df_delays["strong_wind"].value_counts()

# %%
396/len(df_delays)

# %%
df_delays["poor_weather"].value_counts()

# %%
1760/len(df_delays)

# %%
df_clear = df[(df["poor_weather"] == 0) & (df["strong_wind"] == 0) & (df["precip_any"] == 0) & (df["low_visibility"] == 0)]
len(df_clear)

# %%
2106/18044

# %%
df_ontime = df[(df["DEP_DELAY"] <= 60) | (df["CANCELLED"] == 1.0)]
df_ontime

# %%
df_ontime["low_visibility"].value_counts()

# %%
1449/len(df_ontime)

# %%
df_ontime["precip_any"].value_counts()

# %%
4111/len(df_ontime)

# %%
df_ontime["poor_weather"].value_counts()

# %%
5177/len(df_ontime)

# %%
df_ontime["strong_wind"].value_counts()

# %%
1437/len(df_ontime)

# %%
1760 + 5177

# %%
1760/6937

# %%
2106/3881

# %%
df["DEP_DELAY"].describe()

# %%
df["precip_mm"].value_counts()

# %%
from matplotlib import pyplot as plt
import seaborn as sns

# %%
df_airline = df.groupby("OP_UNIQUE_CARRIER").agg({"DEP_DELAY": "mean", "FL_DATE": "count"}).reset_index()
df_airline

# %%
ax = sns.boxplot(x="poor_weather", y="DEP_DELAY", data=df, showfliers=False)
ax.set_title("Departure Delays Grouped By Weather Conditions")
ax.set_xlabel("Poor Weather")
ax.set_ylabel("Departure Delay (minutes)")

plt.ylim(-30, 120)
plt.show()

# %%



