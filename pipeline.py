"""HR Analytics DataOps pipeline. Run --once, --test-imputation, or schedule every 120 seconds."""
import argparse
import json
import logging
import time
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from tempfile import TemporaryDirectory
from unittest.mock import patch
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.stats import chi2_contingency
from sklearn.preprocessing import MinMaxScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

BASE = Path(__file__).resolve().parent
OUTPUT = BASE / "output"
CHARTS = OUTPUT / "charts"
REPORTS = OUTPUT / "reports"
LOGS = OUTPUT / "logs"
EVENT_FILE = LOGS / "activity.jsonl"
DATASET = BASE / "WA_Fn-UseC_-HR-Employee-Attrition.csv"

def configure(output):
    global OUTPUT, CHARTS, REPORTS, LOGS, EVENT_FILE
    OUTPUT = Path(output).resolve()
    CHARTS, REPORTS, LOGS = (OUTPUT / name for name in ("charts", "reports", "logs"))
    for folder in (CHARTS, REPORTS, LOGS):
        folder.mkdir(parents=True, exist_ok=True)
    EVENT_FILE = LOGS / "activity.jsonl"
    logging.basicConfig(filename=LOGS / "pipeline.log", level=logging.INFO,
                        format="%(asctime)s - %(levelname)s - %(message)s", force=True)

def log_event(event):
    event = {**event, "timestamp": datetime.now().astimezone().isoformat(timespec="seconds")}
    with EVENT_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, default=str) + "\n")
    logging.info(str(event))
    print(f"[{event['timestamp']}] {event['step']}: {event['status']}", flush=True)

# ------------------------------------------------------------
# STEP 1.3: DATA PRE-PROCESSING
# ------------------------------------------------------------

def preprocess(data, run_id=None):

    start_time = time.time()

    # Work on a copy to preserve the original dataset
    data = data.copy()
    if not data["Attrition"].isin(["Yes", "No"]).all():
        raise ValueError("Attrition must contain only Yes/No; target labels are not imputed.")

    print("\n" + "=" * 65)
    print("STEP 1.3: DATA PRE-PROCESSING")
    print("=" * 65)

    log_event({
        "run_id": run_id,
        "step": "1.3 Pre-processing",
        "status": "Started"
    })

    try:

         # 1. DISPLAY DATASET DIMENSIONS
 
        rows, columns = data.shape

        print("\n1. Dataset Dimensions")
        print("-" * 50)

        print("Number of records:", rows)
        print("Number of columns:", columns)

         # 2. DISPLAY SUMMARY STATISTICS
 
        print("\n2. Summary Statistics")
        print("-" * 50)

        summary = data.describe(include="all")

        print(summary.to_string())

        summary.to_csv(
            REPORTS / "summary_statistics.csv"
        )

        # Additional business-specific summary statistics
        print("\nKey HR Statistics:")

        print(
            "Average age:",
            round(data["Age"].mean(), 2),
            "years"
        )

        print(
            "Average monthly income:",
            round(data["MonthlyIncome"].mean(), 2)
        )

        print(
            "Average salary hike:",
            round(data["PercentSalaryHike"].mean(), 2),
            "%"
        )

        print(
            "Average working experience:",
            round(data["TotalWorkingYears"].mean(), 2),
            "years"
        )

        log_event({
            "run_id": run_id,
            "step": "Summary Statistics",
            "status": "Success",
            "rows": rows,
            "columns": columns
        })

         # 3. IDENTIFY NUMERICAL AND CATEGORICAL COLUMNS
 
        numeric_cols = data.select_dtypes(
            include=np.number
        ).columns.tolist()

        categorical_cols = data.select_dtypes(
            include=["object", "category", "string"]
        ).columns.tolist()

        print("\n3. Column Classification")
        print("-" * 50)

        print("Numerical columns:", len(numeric_cols))
        print(numeric_cols)

        print("\nCategorical columns:", len(categorical_cols))
        print(categorical_cols)

         # 4. DISPLAY DATA TYPES
 
        print("\n4. Data Types")
        print("-" * 50)

        data_types = pd.DataFrame({
            "Column": data.columns,
            "Data_Type": data.dtypes.astype(str).values
        })

        print(data_types.to_string(index=False))

        data_types.to_csv(
            REPORTS / "data_types.csv",
            index=False
        )

        log_event({
            "run_id": run_id,
            "step": "Data Type Analysis",
            "status": "Success",
            "numerical_columns": len(numeric_cols),
            "categorical_columns": len(categorical_cols)
        })

         # 5. CHECK MISSING VALUES BEFORE IMPUTATION
 
        print("\n5. Missing Values Before Imputation")
        print("-" * 50)

        missing_before = data.isnull().sum()

        total_missing_before = int(
            missing_before.sum()
        )

        print(missing_before.to_string())

        print(
            "\nTotal missing values:",
            total_missing_before
        )

        log_event({
            "run_id": run_id,
            "step": "Missing Value Detection",
            "status": "Success",
            "missing_values": total_missing_before
        })

         # 6. IMPUTE MISSING NUMERICAL VALUES
 
        print("\n6. Numerical Missing Value Imputation")
        print("-" * 50)

        numeric_imputed = 0

        for col in numeric_cols:

            missing_count = int(
                data[col].isnull().sum()
            )

            if missing_count > 0:

                median_value = data[col].median()

                if pd.isna(median_value):
                    raise ValueError(
                        f"Cannot calculate median for {col}"
                    )

                data[col] = data[col].fillna(
                    median_value
                )

                numeric_imputed += missing_count

                print(
                    f"{col}: {missing_count} missing values "
                    f"replaced with median = {median_value}"
                )

        if numeric_imputed == 0:

            print(
                "No missing numerical values found. "
                "Imputation was not required."
            )

        log_event({
            "run_id": run_id,
            "step": "Numerical Imputation",
            "status": "Success",
            "method": "Median",
            "values_imputed": numeric_imputed
        })

         # 7. IMPUTE MISSING CATEGORICAL VALUES
 
        print("\n7. Categorical Missing Value Imputation")
        print("-" * 50)

        categorical_imputed = 0

        for col in categorical_cols:

            missing_count = int(
                data[col].isnull().sum()
            )

            if missing_count > 0:

                mode_values = data[col].mode()

                if mode_values.empty:
                    raise ValueError(
                        f"Cannot calculate mode for {col}"
                    )

                mode_value = mode_values.iloc[0]

                data[col] = data[col].fillna(
                    mode_value
                )

                categorical_imputed += missing_count

                print(
                    f"{col}: {missing_count} missing values "
                    f"replaced with mode = {mode_value}"
                )

        if categorical_imputed == 0:

            print(
                "No missing categorical values found. "
                "Imputation was not required."
            )

        log_event({
            "run_id": run_id,
            "step": "Categorical Imputation",
            "status": "Success",
            "method": "Mode",
            "values_imputed": categorical_imputed
        })

         # 8. CHECK MISSING VALUES AFTER IMPUTATION
 
        print("\n8. Missing Values After Imputation")
        print("-" * 50)

        missing_after = data.isnull().sum()

        total_missing_after = int(
            missing_after.sum()
        )

        missing_report = pd.DataFrame({
            "Column": data.columns,
            "Missing_Before": missing_before.values,
            "Missing_After": missing_after.values,
            "Values_Imputed": (
                missing_before - missing_after
            ).values
        })

        print(missing_report.to_string(index=False))

        print(
            "\nTotal missing values before:",
            total_missing_before
        )

        print(
            "Total missing values after:",
            total_missing_after
        )

        print(
            "Total values imputed:",
            total_missing_before - total_missing_after
        )

        missing_report.to_csv(
            REPORTS / "missing_values.csv",
            index=False
        )

        # Verify that imputation was successful
        if total_missing_after > 0:

            raise ValueError(
                "Missing values remain after imputation."
            )

        log_event({
            "run_id": run_id,
            "step": "Missing Value Verification",
            "status": "Success",
            "missing_values_before": total_missing_before,
            "missing_values_after": total_missing_after,
            "total_values_imputed": (
                total_missing_before - total_missing_after
            )
        })

         # 9. CHECK DUPLICATE RECORDS
 
        print("\n9. Duplicate Record Analysis")
        print("-" * 50)

        duplicate_count = int(
            data.duplicated().sum()
        )

        print(
            "Number of duplicate records:",
            duplicate_count
        )

        # Report duplicates without silently removing records
        log_event({
            "run_id": run_id,
            "step": "Duplicate Record Analysis",
            "status": "Success",
            "duplicate_records": duplicate_count
        })

         # 10. IDENTIFY NON-INFORMATIVE FEATURES
 
        print("\n10. Non-Informative Feature Identification")
        print("-" * 50)

        # Employee identifier
        identifier_cols = [
            col for col in ["EmployeeNumber"]
            if col in data.columns
        ]

        # Automatically identify constant columns
        constant_cols = [
            col for col in data.columns
            if data[col].nunique(dropna=False) <= 1
        ]

        exclude_columns = sorted(
            set(identifier_cols + constant_cols)
        )

        print("Identifier columns:", identifier_cols)
        print("Constant columns:", constant_cols)

        print(
            "Columns excluded from normalization:",
            exclude_columns
        )

        excluded_features = pd.DataFrame({
            "Column": exclude_columns,
            "Reason": [
                "Employee Identifier"
                if col in identifier_cols
                else "Constant Feature"
                for col in exclude_columns
            ]
        })

        excluded_features.to_csv(
            REPORTS / "excluded_features.csv",
            index=False
        )

        log_event({
            "run_id": run_id,
            "step": "Feature Screening",
            "status": "Success",
            "excluded_columns": exclude_columns
        })

         # 11. NORMALIZE NUMERICAL FEATURES
 
        print("\n11. Numerical Feature Normalization")
        print("-" * 50)

        scale_cols = [
            col for col in numeric_cols
            if col not in exclude_columns
            and col != "Attrition"
        ]

        # Maintain a separate normalized dataset
        normalized = data.copy()

        if scale_cols:

            scaler = MinMaxScaler(
                feature_range=(0, 1)
            )

            normalized[scale_cols] = (
                scaler.fit_transform(
                    data[scale_cols]
                )
            )

            normalization_report = pd.DataFrame({
                "Column": scale_cols,
                "Original_Min": data[scale_cols].min().values,
                "Original_Max": data[scale_cols].max().values,
                "Normalized_Min": (
                    normalized[scale_cols].min().values
                ),
                "Normalized_Max": (
                    normalized[scale_cols].max().values
                )
            })

        else:

            normalization_report = pd.DataFrame(
                columns=[
                    "Column",
                    "Original_Min",
                    "Original_Max",
                    "Normalized_Min",
                    "Normalized_Max"
                ]
            )

        print(
            "Number of normalized features:",
            len(scale_cols)
        )

        print(
            normalization_report.to_string(index=False)
        )

        normalization_report.to_csv(
            REPORTS / "normalization_report.csv",
            index=False
        )

        print("\nNormalized Dataset Preview:")

        print(
            normalized[scale_cols].head().to_string()
        )

        log_event({
            "run_id": run_id,
            "step": "Data Normalization",
            "status": "Success",
            "method": "MinMaxScaler",
            "normalized_features": len(scale_cols),
            "excluded_columns": exclude_columns
        })

         # 12. SAVE CLEANED AND NORMALIZED DATASETS
 
        print("\n12. Saving Processed Datasets")
        print("-" * 50)

        cleaned_file = (
            OUTPUT / "HR_Analytics_Cleaned.csv"
        )

        normalized_file = (
            OUTPUT / "HR_Analytics_Normalized.csv"
        )

        data.to_csv(
            cleaned_file,
            index=False
        )

        normalized.to_csv(
            normalized_file,
            index=False
        )

        print("Cleaned dataset saved:", cleaned_file)
        print("Normalized dataset saved:", normalized_file)

         # 13. GENERATE PREPROCESSING SUMMARY
 
        duration = round(
            time.time() - start_time, 2
        )

        preprocessing_summary = {
            "run_id": run_id,
            "timestamp": datetime.now().isoformat(
                timespec="seconds"
            ),
            "rows_processed": len(data),
            "total_columns": len(data.columns),
            "numerical_columns": len(numeric_cols),
            "categorical_columns": len(categorical_cols),
            "missing_values_before": total_missing_before,
            "missing_values_after": total_missing_after,
            "numerical_values_imputed": numeric_imputed,
            "categorical_values_imputed": categorical_imputed,
            "duplicate_records": duplicate_count,
            "normalized_features": len(scale_cols),
            "excluded_features": exclude_columns,
            "duration_seconds": duration,
            "status": "Success"
        }

        with open(
            REPORTS / "preprocessing_summary.json",
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                preprocessing_summary,
                file,
                indent=4,
                default=str
            )

         # 14. LOG PREPROCESSING COMPLETION
 
        log_event({
            "run_id": run_id,
            "step": "1.3 Pre-processing",
            "status": "Success",
            "rows": len(data),
            "columns": len(data.columns),
            "missing_values_before": total_missing_before,
            "missing_values_after": total_missing_after,
            "normalized_features": len(scale_cols),
            "duration_seconds": duration
        })

        print("\n" + "=" * 65)
        print("PRE-PROCESSING COMPLETED SUCCESSFULLY")
        print("Execution time:", duration, "seconds")
        print("=" * 65)

        # Return cleaned, unscaled data for EDA
        return data

    except Exception as error:

        log_event({
            "run_id": run_id,
            "step": "1.3 Pre-processing",
            "status": "Failed",
            "error": str(error),
            "duration_seconds": round(
                time.time() - start_time, 2
            )
        })

        logging.exception("Preprocessing failed")

        raise

# 1.4 Exploratory Data Analysis

def cramers_v(x, y):
    table = pd.crosstab(x, y)
    if min(table.shape) < 2:
        return np.nan
    chi2 = chi2_contingency(table, correction=False)[0]
    return float(np.sqrt(chi2 / (table.to_numpy().sum() * (min(table.shape)-1))))


def perform_eda(data, run_id=None):
    data = data.copy()
    stage = '1.4 Exploratory Data Analysis'
    start = time.monotonic()
    def event(step, status='Success', **details):
        log_event(dict(run_id=run_id, step=step, status=status, **details))
    def save_chart(name, title, draw, size=(8, 5)):
        fig, ax = plt.subplots(figsize=size)
        try:
            draw(ax)
            ax.set_title(title)
            fig.tight_layout()
            temp = CHARTS / ('.' + name + '.tmp')
            fig.savefig(temp, format='png', dpi=125)
            temp.replace(CHARTS / (name + '.png'))
        finally:
            plt.close(fig)
    event(stage, 'Started')
    try:
        excluded = [c for c in data if c == 'EmployeeNumber' or data[c].nunique() <= 1]
        features = data.drop(columns=excluded + ['Attrition'])
        target = data['Attrition'].map({'No': 0, 'Yes': 1})
        if target.isna().any() or target.nunique() != 2:
            raise ValueError('EDA requires both valid Attrition classes')
        numeric = features.select_dtypes(include='number')
        corr = numeric.corr(method='pearson')
        corr.to_csv(REPORTS / 'numeric_correlations.csv')
        pairs = corr.where(np.triu(np.ones(corr.shape, dtype=bool), k=1)).stack().reset_index()
        pairs.columns = ['Feature_1', 'Feature_2', 'Correlation']
        pairs = pairs.loc[pairs.Correlation.abs() >= .70].copy()
        pairs = pairs.sort_values('Correlation', key=lambda x: x.abs(), ascending=False)
        pairs.to_csv(REPORTS / 'strong_numeric_correlations.csv', index=False)
        save_chart('correlation_heatmap', 'Pearson numerical correlations', lambda ax: sns.heatmap(corr, cmap='coolwarm', center=0, vmin=-1, vmax=1, ax=ax), (13, 10))
        event('Numerical Correlations', features=len(numeric.columns))

        # Pearson correlation with a binary target equals point-biserial correlation.
        assoc = numeric.corrwith(target).rename('Correlation').rename_axis('Feature').reset_index()
        assoc = assoc.sort_values('Correlation', key=lambda x: x.abs(), ascending=False)
        assoc.to_csv(REPORTS / 'attrition_correlations.csv', index=False)
        save_chart('attrition_correlations', 'Numerical association with attrition (point-biserial)', lambda ax: sns.barplot(data=assoc, x='Correlation', y='Feature', color='C0', ax=ax), (9, 9))
        event('Numerical–Categorical Correlations')

        categorical = features.select_dtypes(exclude='number').columns.tolist() + ['Attrition']
        matrix = pd.DataFrame([[cramers_v(data[a], data[b]) for b in categorical] for a in categorical], index=categorical, columns=categorical)
        matrix.to_csv(REPORTS / 'categorical_associations.csv')
        save_chart('categorical_associations', "Categorical associations (Cramér's V)", lambda ax: sns.heatmap(matrix, annot=True, fmt='.2f', vmin=0, vmax=1, cmap='Blues', ax=ax), (10, 8))
        event('Categorical Associations', features=len(categorical))

        binned = data.copy()
        binned['AgeGroup'] = pd.cut(data.Age, [-np.inf,25,35,45,55,np.inf], labels=['<=25','26-35','36-45','46-55','56+'])
        binned['IncomeGroup'] = pd.cut(data.MonthlyIncome, bins=3, labels=['Low','Medium','High'])
        binned['ExperienceGroup'] = pd.cut(data.TotalWorkingYears, [-np.inf,5,10,20,30,np.inf], labels=['0-5','6-10','11-20','21-30','31+'])
        binned.to_csv(OUTPUT / 'HR_Analytics_With_Bins.csv', index=False)
        binned.to_csv(OUTPUT / 'HR_Analytics_Binned.csv', index=False)
        bin_summary = pd.concat([binned[c].value_counts(sort=False).rename_axis('Bin').reset_index(name='Count').assign(Feature=c) for c in ['AgeGroup','IncomeGroup','ExperienceGroup']], ignore_index=True)
        bin_summary.to_csv(REPORTS / 'binning_summary.csv', index=False)
        event('Binning', features=3)

        encoded = pd.get_dummies(binned.drop(columns=excluded + ['Attrition']), drop_first=True, dtype=int)
        encoded['Attrition_Encoded'] = target
        encoded.to_csv(OUTPUT / 'HR_Analytics_Encoded.csv', index=False)
        event('Encoding', columns=len(encoded.columns))

        # Fit on original predictors only: no ID, constants, target proxies or redundant bins.
        X = pd.get_dummies(features, drop_first=True, dtype=int)
        X_train, X_test, y_train, y_test = train_test_split(X, target, test_size=.2, random_state=42, stratify=target)
        model = RandomForestClassifier(n_estimators=100, random_state=42, class_weight='balanced', n_jobs=1)
        model.fit(X_train, y_train)
        importance = pd.DataFrame({'Feature': X.columns, 'Importance': model.feature_importances_}).sort_values('Importance', ascending=False)
        importance.to_csv(REPORTS / 'feature_importance.csv', index=False)
        save_chart('feature_importance', 'Random Forest: top 15 encoded predictors', lambda ax: sns.barplot(data=importance.head(15), x='Importance', y='Feature', color='C0', ax=ax), (10, 7))
        event('Feature Importance', training_rows=len(X_train), holdout_rows=len(X_test))

        for col in ['Age','MonthlyIncome','TotalWorkingYears','DistanceFromHome','DailyRate']:
            save_chart(f'hist_{col}', f'Distribution of {col}', lambda ax, col=col: sns.histplot(data=data, x=col, kde=True, color='C0', ax=ax))
        save_chart('attrition_count', 'Employee attrition counts', lambda ax: sns.countplot(data=data, x='Attrition', color='C0', ax=ax))
        event('Univariate Analysis')
        for col, name in [('Age','age_vs_attrition'),('MonthlyIncome','income_vs_attrition')]:
            save_chart(name, f'{col} vs attrition', lambda ax, col=col: sns.boxplot(data=data, x='Attrition', y=col, color='C0', ax=ax))
        save_chart('age_income_scatter', 'Age vs monthly income by attrition', lambda ax: sns.scatterplot(data=data, x='Age', y='MonthlyIncome', hue='Attrition', alpha=.6, ax=ax))
        for col in ['OverTime','JobRole']:
            rates = data.assign(Left=target).groupby(col, observed=True).Left.agg(['mean','size']).reset_index()
            rates['AttritionRatePercent'] = rates['mean'] * 100
            rates = rates.drop(columns='mean')
            rates.to_csv(REPORTS / f'{col.lower()}_attrition_rates.csv', index=False)
            save_chart(f'{col.lower()}_vs_attrition', f'Attrition rate by {col}', lambda ax, rates=rates, col=col: sns.barplot(data=rates, x='AttritionRatePercent', y=col, color='C0', ax=ax), (10, 6))
        event('Bivariate Analysis')
        event(stage, duration_seconds=round(time.monotonic()-start,2), rows=len(data))
    except Exception as exc:
        event(stage, 'Failed', error=str(exc))
        raise


def run_pipeline():
    start = time.monotonic()
    run_id = datetime.now().strftime('%Y%m%d_%H%M%S') + '_' + uuid4().hex[:8]
    log_event(dict(run_id=run_id, step='Pipeline', status='Started'))
    try:
        data = pd.read_csv(DATASET)
        log_event(dict(run_id=run_id, step='Dataset loading', status='Success', rows=len(data), columns=len(data.columns)))
        cleaned = preprocess(data, run_id=run_id)
        perform_eda(cleaned, run_id=run_id)
        log_event(dict(run_id=run_id, step='Pipeline', status='Success', rows_processed=len(cleaned), duration_seconds=round(time.monotonic()-start,2)))
    except Exception as exc:
        logging.exception('Pipeline failed')
        log_event(dict(run_id=run_id, step='Pipeline', status='Failed', error=str(exc), duration_seconds=round(time.monotonic()-start,2)))
        raise


def test_imputation():
    raw = pd.read_csv(DATASET)
    test = raw.copy()
    for i, c in [(0,'Age'),(5,'MonthlyIncome'),(10,'TotalWorkingYears'),(15,'OverTime')]:
        test.loc[i,c] = np.nan
    with TemporaryDirectory() as d:
        out = Path(d); reports = out / 'reports'; reports.mkdir()
        with patch.dict(globals(), {'OUTPUT':out,'REPORTS':reports,'log_event':lambda event: None}):
            cleaned = preprocess(test, run_id='TEST_IMPUTATION')
            report = pd.read_csv(reports / 'missing_values.csv')
            assert report.Missing_Before.sum() == 4
            assert report.Missing_After.sum() == 0
            for i,c in [(0,'Age'),(5,'MonthlyIncome'),(10,'TotalWorkingYears')]:
                assert cleaned.loc[i,c] == test[c].median()
            assert cleaned.loc[15,'OverTime'] == test.OverTime.mode().iloc[0]
            assert len(cleaned) == len(raw)
    print('PASS: 4 artificial missing values imputed; production files untouched.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=DATASET)
    parser.add_argument('--output', type=Path, default=OUTPUT)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--once', action='store_true')
    mode.add_argument('--test-imputation', action='store_true')
    args = parser.parse_args()
    DATASET = args.input.resolve()
    if args.test_imputation:
        test_imputation()
    else:
        configure(args.output)
        if args.once:
            run_pipeline()
        else:
            from apscheduler.schedulers.blocking import BlockingScheduler
            scheduler = BlockingScheduler()
            scheduler.add_job(run_pipeline, 'interval', seconds=120, id='hr_analytics_pipeline', max_instances=1, coalesce=True, next_run_time=datetime.now().astimezone())
            print('Scheduler started: every 120 seconds. Ctrl+C to stop.', flush=True)
            try:
                scheduler.start()
            except (KeyboardInterrupt, SystemExit):
                print('Scheduler stopped.')
