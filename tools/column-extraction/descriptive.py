
# =====================================================================
# 1. SETUP
# =====================================================================
import sys

import pandas as pd
import matplotlib
matplotlib.use("Agg")                    
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt

pd.set_option("display.max_columns", None)   # never hide columns when printing
pd.set_option("display.width", 200)          # allow wide lines before wrapping
sns.set_theme(style="whitegrid")             # one consistent look for all plots

# usage: python descriptive.py [DATA_XLSX]
DATA_FILE = sys.argv[1] if len(sys.argv) > 1 else "descriptive_side.xlsx"   

OUT_DIR = Path("output")                # "output" folder in the current directory
OUT_DIR.mkdir(exist_ok=True)

tables = {}     # title -> table   (everything in here goes into the Word report)
figures = {}    # title -> image   (everything in here goes into the Word report)


# =====================================================================
# 2. LOAD AND CLEAN THE DATA
# =====================================================================
df = pd.read_excel(DATA_FILE)            # for a CSV: df = pd.read_csv(DATA_FILE)
print("Data shape:", df.shape)

langs = ["l1", "l2", "l3", "l4"]

numeric_cols = ["yoe", "age", "n_languages",
                "l1_age", "l2_age", "l3_age", "l4_age",
                "l1_infancia", "l2_infancia", "l3_infancia", "l4_infancia",
                "l1_adultez", "l2_adultez", "l3_adultez", "l4_adultez",
                "nivelespanolhablado_actual", "nivelespanolleido_actual", "nivelespanolescrito_actual"]

for col in numeric_cols:
    df[col] = pd.to_numeric(df[col], errors="coerce")   # anything that isn't a number becomes NaN

for slot in langs:
    df[slot] = df[slot].str.strip().str.title()          # "basque " -> "Basque"


# =====================================================================
# 3. HELPER FUNCTIONS
# =====================================================================
def freq_table(series):
    """Count + % for a categorical variable (missing values left out)."""
    t = series.value_counts().to_frame("n")
    t["%"] = (t["n"] / t["n"].sum() * 100).round(1)
    return t


def describe_numeric(data, columns, labels):
    """n, mean, SD, median, min, max, range for continuous variables."""
    rows = []
    for col, label in zip(columns, labels):
        x = data[col].dropna()
        rows.append({
            "Variable": label,
            "n": x.count(),
            "Mean": x.mean(),
            "SD": x.std(),               # sample SD, same as SPSS/R
            "Median": x.median(),
            "Min": x.min(),
            "Max": x.max(),
            "Range": x.max() - x.min(),
        })
    return pd.DataFrame(rows).round(2)


def save_fig(fig, filename, title):
    """Save a plot to the output folder and remember it for the report."""
    path = OUT_DIR / filename
    fig.tight_layout()
    fig.savefig(path, dpi=300)
    figures[title] = path
    plt.close(fig)


def collapse(lang):
    """Group languages into Spanish / Basque / Other / None."""
    if pd.isna(lang):
        return "None"                    # no language in this slot
    if lang in ["Basque", "Spanish"]:
        return lang
    return "Other"


# =====================================================================
# 4. DATA CHECKS (printed only, not in the report)
# =====================================================================
print("\n========== DATA CHECKS ==========")

# 4a. Impossible ages of acquisition
for slot in langs:
    bad = df[(df[f"{slot}_age"] > df["age"]) | (df[f"{slot}_age"] > 50)]
    print(f"\n{slot.upper()}: {len(bad)} suspicious age(s) of acquisition")
    if len(bad) > 0:
        print(bad[["id", slot, f"{slot}_age", "age"]])

# 4b. Language listed but age of acquisition empty
for slot in langs:
    missing = df[df[slot].notna() & df[f"{slot}_age"].isna()]
    print(f"\n{slot.upper()}: {len(missing)} with a language but no age of acquisition")
    if len(missing) > 0:
        print(missing[["id", slot, f"{slot}_age"]])

# 4c. Amount of use should add up to about 100%
for period in ["infancia", "adultez"]:
    cols = [f"{slot}_{period}" for slot in langs]
    total = df[cols].sum(axis=1, min_count=1)
    off = df[(total - 100).abs() > 5]
    print(f"\n{period}: {len(off)} people whose use doesn't add up to ~100%")
    if len(off) > 0:
        print(off[["id"] + cols].assign(total=total))

# 4d. Suspicious Spanish proficiency scores (below 6)
dom_cols = ["nivelespanolhablado_actual", "nivelespanolleido_actual", "nivelespanolescrito_actual"]
low = df[(df[dom_cols] < 6).any(axis=1)]
print(f"\nSpanish proficiency: {len(low)} people with a score below 6")
if len(low) > 0:
    print(low[["id", "l1"] + dom_cols])

# 4e. Unusual or missing years of education
odd = df[(df["yoe"] > 25) | (df["yoe"] < 10)]
print(f"\nYears of education: {len(odd)} people above 25 or below 10")
if len(odd) > 0:
    print(odd[["id", "age", "yoe"]])
print("Missing yoe:", df[df["yoe"].isna()]["id"].tolist())


# =====================================================================
# 5. GENDER
# =====================================================================
print("\n========== GENDER ==========")

df["gender_clean"] = df["gender"].map({1: "Male", 2: "Female"})

gender_table = freq_table(df["gender_clean"])
print(gender_table)
tables["Gender"] = gender_table

fig, ax = plt.subplots(figsize=(5, 4))
sns.countplot(data=df, x="gender_clean", ax=ax)
ax.set_title("Gender")
ax.set_xlabel("")
ax.set_ylabel("Number of participants")
save_fig(fig, "gender.png", "Gender distribution")


# =====================================================================
# 6. AGE, YEARS OF EDUCATION, NUMBER OF LANGUAGES
# =====================================================================
print("\n========== DEMOGRAPHICS ==========")

demo_table = describe_numeric(
    df,
    ["age", "yoe", "n_languages"],
    ["Age (years)", "Years of education", "Number of languages"],
)
print(demo_table)
tables["Demographics (continuous)"] = demo_table

fig, axes = plt.subplots(1, 2, figsize=(10, 4))

sns.histplot(df["age"], bins=10, kde=True, ax=axes[0])
axes[0].set_title("Age")
axes[0].set_xlabel("Age (years)")
axes[0].set_ylabel("Number of participants")

sns.histplot(df["yoe"], bins=10, kde=True, ax=axes[1])
axes[1].set_title("Years of education")
axes[1].set_xlabel("Years")
axes[1].set_ylabel("Number of participants")

save_fig(fig, "age_yoe.png", "Age and years of education")


# =====================================================================
# 7. LANGUAGE PROFILE
# =====================================================================
print("\n========== LANGUAGE PROFILE ==========")

profile_names = {1: "Monolingual", 2: "Bilingual", 3: "Trilingual", 4: "Quadrilingual"}
order = ["Monolingual", "Bilingual", "Trilingual", "Quadrilingual"]

df["profile"] = df["n_languages"].map(profile_names)

profile_table = freq_table(df["profile"]).reindex(order).fillna(0)
print(profile_table)
tables["Language profile"] = profile_table

fig, ax = plt.subplots(figsize=(6, 4))
sns.countplot(data=df, x="profile", order=order, ax=ax)
ax.set_title("Language profile")
ax.set_xlabel("")
ax.set_ylabel("Number of participants")
save_fig(fig, "profile.png", "Language profile")


# =====================================================================
# 8. L1-L4 LANGUAGES
# =====================================================================
print("\n========== LANGUAGES L1-L4 ==========")

# 8a. Every language, per slot (% of people who have that slot)
for slot in langs:
    t = freq_table(df[slot])
    print(f"\n{slot.upper()} language")
    print(t)
    tables[f"{slot.upper()} language (all languages)"] = t

# 8b. Summary: Spanish / Basque / Other / None (% of all participants)
groups = ["Spanish", "Basque", "Other", "None"]
summary = pd.DataFrame(index=groups)

for slot in langs:
    counts = df[slot].apply(collapse).value_counts().reindex(groups, fill_value=0)
    summary[f"{slot.upper()} n"] = counts
    summary[f"{slot.upper()} %"] = (counts / len(df) * 100).round(1)

summary.loc["Total"] = summary.sum()
n_cols = [c for c in summary.columns if c.endswith(" n")]
summary[n_cols] = summary[n_cols].astype(int)

print(summary)
tables["Language identity L1-L4 (Spanish / Basque / Other)"] = summary

# 8c. L1 x L2 crosstab: counts and row %
crosstab = pd.crosstab(df["l1"], df["l2"].apply(collapse), margins=True, margins_name="Sum")
print(crosstab)
tables["L1 (rows) x L2 (columns) crosstab (n)"] = crosstab

crosstab_pct = (pd.crosstab(df["l1"], df["l2"].apply(collapse), normalize="index") * 100).round(1)
print(crosstab_pct)
tables["L1 (rows) x L2 (columns) crosstab (% within each L1)"] = crosstab_pct

# 8d. Plots
fig, axes = plt.subplots(2, 2, figsize=(11, 8))
for slot, ax in zip(langs, axes.flat):
    sns.countplot(data=df, y=slot, order=df[slot].value_counts().index, ax=ax)
    ax.set_title(f"{slot.upper()} language (n = {df[slot].notna().sum()})")
    ax.set_xlabel("Number of participants")
    ax.set_ylabel("")
save_fig(fig, "languages_by_slot.png", "Languages by slot (L1-L4)")

plot_data = summary.drop(index="Total")[n_cols]
plot_data.columns = ["L1", "L2", "L3", "L4"]

fig, ax = plt.subplots(figsize=(7, 5))
plot_data.T.plot(kind="bar", stacked=True, ax=ax)
ax.set_title("Language identity by slot")
ax.set_xlabel("")
ax.set_ylabel("Number of participants")
ax.tick_params(axis="x", rotation=0)
ax.legend(title="")
save_fig(fig, "language_identity_summary.png", "Language identity by slot (Spanish / Basque / Other)")


# =====================================================================
# 9. AGE OF ACQUISITION BY SLOT (L1-L4)
# =====================================================================
print("\n========== AGE OF ACQUISITION (L1-L4) ==========")

aoa_table = describe_numeric(
    df,
    ["l1_age", "l2_age", "l3_age", "l4_age"],
    ["L1 - Age of acquisition", "L2 - Age of acquisition",
     "L3 - Age of acquisition", "L4 - Age of acquisition"],
)
print(aoa_table)
tables["Age of acquisition (years), L1-L4"] = aoa_table

aoa_long = df.melt(value_vars=["l1_age", "l2_age", "l3_age", "l4_age"],
                   var_name="Language", value_name="AoA").dropna()
aoa_long["Language"] = aoa_long["Language"].str[:2].str.upper()     # "l2_age" -> "L2"

fig, ax = plt.subplots(figsize=(7, 5))
sns.boxplot(data=aoa_long, x="Language", y="AoA", ax=ax, showfliers=False)
sns.stripplot(data=aoa_long, x="Language", y="AoA", ax=ax, color="black", alpha=0.4, size=4)
ax.set_title("Age of acquisition by language slot")
ax.set_xlabel("")
ax.set_ylabel("Age of acquisition (years)")
save_fig(fig, "aoa.png", "Age of acquisition, L1-L4")


# =====================================================================
# 10. AMOUNT OF USE BY SLOT (L1-L4)
# =====================================================================
print("\n========== AMOUNT OF USE (L1-L4) ==========")

rows = []
for slot in langs:
    inf = df[f"{slot}_infancia"]
    adu = df[f"{slot}_adultez"]
    rows.append({
        "Language": slot.upper(),
        "Childhood n": inf.count(),
        "Childhood mean": inf.mean(),
        "Childhood SD": inf.std(),
        "Adulthood n": adu.count(),
        "Adulthood mean": adu.mean(),
        "Adulthood SD": adu.std(),
    })

use_table = pd.DataFrame(rows).round(1)
print(use_table)
tables["Amount of use (%), L1-L4: childhood vs adulthood"] = use_table

long_rows = []
for slot in langs:
    for period, label in [("infancia", "Childhood"), ("adultez", "Adulthood")]:
        for value in df[f"{slot}_{period}"].dropna():
            long_rows.append({"Language": slot.upper(), "Period": label, "Use (%)": value})

use_long = pd.DataFrame(long_rows)

fig, ax = plt.subplots(figsize=(8, 5))
sns.barplot(data=use_long, x="Language", y="Use (%)", hue="Period", errorbar="sd", ax=ax)
ax.set_title("Amount of use by language slot: childhood vs adulthood")
ax.set_xlabel("")
ax.set_ylabel("Mean use (%)")
ax.legend(title="")
save_fig(fig, "amount_of_use.png", "Amount of use (%), L1-L4")


# =====================================================================
# 11. SPANISH vs BASQUE: AGE OF ACQUISITION AND AMOUNT OF USE
# =====================================================================
print("\n========== SPANISH vs BASQUE ==========")

# 11a. One row per person per language
parts = []
for slot in langs:
    part = df[["id", "l1", slot, f"{slot}_age", f"{slot}_infancia", f"{slot}_adultez"]].copy()
    part.columns = ["id", "l1_group", "language", "aoa", "infancia", "adultez"]
    part["slot"] = slot.upper()
    parts.append(part)

lang_long = pd.concat(parts, ignore_index=True).dropna(subset=["language"])
bs = lang_long[lang_long["language"].isin(["Spanish", "Basque"])]

# 11b. Checks
print("Duplicates:", bs.duplicated(["id", "language"]).sum())    # should be 0
print(pd.crosstab(bs["language"], bs["slot"], margins=True, margins_name="Total"))

# 11c. Age of acquisition
aoa_parts = []
for lang in ["Spanish", "Basque"]:
    sub = bs[bs["language"] == lang]
    aoa_parts.append(describe_numeric(sub, ["aoa"], [f"{lang} - Age of acquisition"]))

aoa_bs = pd.concat(aoa_parts, ignore_index=True)
print(aoa_bs)
tables["Age of acquisition (years): Spanish vs Basque"] = aoa_bs

# 11d. Amount of use
rows = []
for lang in ["Spanish", "Basque"]:
    sub = bs[bs["language"] == lang]
    rows.append({
        "Language": lang,
        "Childhood n": sub["infancia"].count(),
        "Childhood mean": sub["infancia"].mean(),
        "Childhood SD": sub["infancia"].std(),
        "Adulthood n": sub["adultez"].count(),
        "Adulthood mean": sub["adultez"].mean(),
        "Adulthood SD": sub["adultez"].std(),
    })

use_bs = pd.DataFrame(rows).round(1)
print(use_bs)
tables["Amount of use (%): Spanish vs Basque"] = use_bs

# 11e. Split by the participant's L1
split = bs.groupby(["language", "l1_group"]).agg(
    n=("id", "count"),
    AoA_mean=("aoa", "mean"),
    AoA_SD=("aoa", "std"),
    Childhood_use_mean=("infancia", "mean"),
    Childhood_use_SD=("infancia", "std"),
    Adulthood_use_mean=("adultez", "mean"),
    Adulthood_use_SD=("adultez", "std"),
).round(2).reset_index()

split = split.rename(columns={"language": "Language", "l1_group": "Participant's L1"})
print(split)
tables["Spanish & Basque by participant's L1: AoA and use"] = split

# 11f. Plots
fig, axes = plt.subplots(1, 2, figsize=(11, 5))

sns.boxplot(data=bs, x="language", y="aoa", order=["Spanish", "Basque"], ax=axes[0], showfliers=False)
sns.stripplot(data=bs, x="language", y="aoa", order=["Spanish", "Basque"], ax=axes[0],
              color="black", alpha=0.4, size=4)
axes[0].set_title("Age of acquisition")
axes[0].set_xlabel("")
axes[0].set_ylabel("Age of acquisition (years)")

use_long_bs = bs.melt(id_vars="language", value_vars=["infancia", "adultez"],
                      var_name="Period", value_name="Use (%)").dropna()
use_long_bs["Period"] = use_long_bs["Period"].map({"infancia": "Childhood", "adultez": "Adulthood"})

sns.barplot(data=use_long_bs, x="language", y="Use (%)", hue="Period",
            order=["Spanish", "Basque"], errorbar="sd", ax=axes[1])
axes[1].set_title("Amount of use")
axes[1].set_xlabel("")
axes[1].set_ylabel("Mean use (%)")
axes[1].legend(title="")

save_fig(fig, "spanish_basque_aoa_use.png", "Spanish vs Basque: age of acquisition and amount of use")


# =====================================================================
# 12. SPANISH PROFICIENCY (DOMINANCE)
# =====================================================================
print("\n========== SPANISH PROFICIENCY ==========")

dom_cols = ["nivelespanolhablado_actual", "nivelespanolleido_actual", "nivelespanolescrito_actual"]
dom_labels = ["Spanish - speaking", "Spanish - reading", "Spanish - writing"]

df["spanish_mean"] = df[dom_cols].mean(axis=1)     # each person's average of the 3 skills

dom_table = describe_numeric(df, dom_cols + ["spanish_mean"], dom_labels + ["Spanish - mean of 3 skills"])
print(dom_table)
tables["Spanish proficiency (current, self-rated, 0-10)"] = dom_table

dom_long = df.melt(value_vars=dom_cols, var_name="Skill", value_name="Rating").dropna()
dom_long["Skill"] = dom_long["Skill"].map(dict(zip(dom_cols, ["Speaking", "Reading", "Writing"])))

fig, ax = plt.subplots(figsize=(7, 5))
sns.boxplot(data=dom_long, x="Skill", y="Rating", ax=ax, showfliers=False)
sns.stripplot(data=dom_long, x="Skill", y="Rating", ax=ax, color="black", alpha=0.3, size=4, jitter=0.25)
ax.set_title("Current Spanish proficiency (self-rated)")
ax.set_xlabel("")
ax.set_ylabel("Rating (0-10)")
ax.set_ylim(0, 10.5)
save_fig(fig, "spanish_dominance.png", "Current Spanish proficiency")


# =====================================================================
# 12b. L2 / L3 CURRENT PROFICIENCY, BY LANGUAGE
# =====================================================================
print("\n========== L2 / L3 PROFICIENCY ==========")

prof_rows = []
for slot, col in [("l2", "nivell2_actual"), ("l3", "nivell3_actual")]:
    df[col] = pd.to_numeric(df[col], errors="coerce")
    for lang in ["Spanish", "Basque", "Other"]:
        x = df[df[slot].apply(collapse) == lang][col].dropna()   # scores of people whose L2 (or L3) is this language
        prof_rows.append({
            "Slot": slot.upper(), "Language": lang, "n": x.count(),
            "Mean": x.mean(), "SD": x.std(), "Median": x.median(),
            "Min": x.min(), "Max": x.max(),
        })

prof_table = pd.DataFrame(prof_rows).round(2)
print(prof_table)
tables["L2 and L3 current proficiency by language"] = prof_table





# =====================================================================
# 13. EXPORT TO WORD  (
# =====================================================================
def fmt(value):
    """Turn one table value into nice text for Word."""
    if pd.isna(value):
        return "-"
    if isinstance(value, float):
        return f"{value:g}"              # 41.0 -> "41", 17.04 -> "17.04"
    return str(value)


def add_table(doc, title, table):
    """Write one pandas table into the Word document."""
    doc.add_heading(title, level=2)

    if isinstance(table.index, pd.RangeIndex):
        data = table                     # index is just 0, 1, 2...: leave it out
    else:
        data = table.reset_index()       # index holds labels (e.g. "Female"): make it a column
        data = data.rename(columns={data.columns[0]: ""})

    word_table = doc.add_table(rows=1, cols=len(data.columns))
    word_table.style = "Light Grid Accent 1"

    for i, col in enumerate(data.columns):
        word_table.rows[0].cells[i].text = str(col)

    for _, row in data.iterrows():
        cells = word_table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = fmt(value)

    doc.add_paragraph()


doc = Document()
doc.styles["Normal"].font.size = Pt(10)

doc.add_heading("Participant descriptives", level=0)
doc.add_paragraph(
    f"N = {len(df)} participants. Categorical variables: n and %. "
    "Continuous variables: n, mean, SD, median, min, max, range. "
    "Missing values are excluded, so n differs between variables."
)

doc.add_heading("Tables", level=1)
for title, table in tables.items():
    add_table(doc, title, table)

doc.add_heading("Figures", level=1)
for title, path in figures.items():
    doc.add_heading(title, level=2)
    doc.add_picture(str(path), width=Inches(6))

report = OUT_DIR / "descriptives_report.docx"
doc.save(report)
print("\nSaved report:", report)
print("Saved plots in:", OUT_DIR)
