# column-extraction

Small Python scripts for a multilingual speech study (Spanish–Basque): questionnaire cleaning, and shared-vocabulary counts.

> **All data in this repository is synthetic. No real participant data is included.** → ```data.zip```

## Setup

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

```bash
cd data
S=../scripts

# 1. Questionnaires (participa/C001.tsv ...)
python $S/aoa_ext.py participa            # -> AoA_extracted_clean.csv   (age of acquisition, use, per language)
python $S/dominance_ext.py participa      # -> dominance_extracted.csv   (self-rated proficiency)
python $S/merge_tsv.py --input participa --output merged   # -> merged.csv / merged.xlsx

# 2. Shared vocabulary across transcripts
python $S/shared_words.py out/transcriptions --min-percent 80

# 3. Audio -> features
cd audio
python ../$S/verify_merge.py ../descriptive_side.xlsx prosodic_features.xlsx

# 5. Participant descriptives (tables, plots, Word report in ./output)
cd ..
python $S/descriptive.py descriptive_side.xlsx
```

## What each script does

| Script | Input | Output |
|---|---|---|
| `aoa_ext.py` | folder of `C*.tsv` questionnaires | languages, age of acquisition, childhood/adult use |
| `dominance_ext.py` | same | current Spanish / L2 / L3 / L4 proficiency |
| `merge_tsv.py` | folder of `.tsv` | one merged CSV + Excel |
| `shared_words.py` | transcript folder | words that appear in ≥ N% of transcripts |
| `descriptive.py` | demographics `.xlsx` | descriptive tables, plots, Word report |

## Planted problems in the fake data

So that the data-check section of `descriptive.py` has something to find:

| Participant | Problem |
|---|---|
| C007 | language 3 acquired after the current age |
| C012 | childhood language use sums to 80% |
| C015 | language 2 written as `basque ` (stray space, lower case) |
| C019 | years of education missing |
| C023 | Spanish speaking score of 4 |
| C031 | years of education = 6 |
| C038 | language 2 listed without an age of acquisition |

C005's ages are written like `2 años` and C003's transcript file has an extra empty first column,
to exercise the scripts' tolerance for messy exports.

