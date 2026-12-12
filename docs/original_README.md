# Corrected EPC Interpretation Dashboard

A Streamlit app for thesis analysis of Energy Performance Certificate (EPC) indicators before and after retrofit interventions.

The app compares:

- Absolute energy change
- Area-normalized EPC indicators
- Denominator-only effects caused by floor-area changes
- Fixed-reference-area corrected EPC indicators
- Real performance change versus area-driven indicator bias

## Why this app matters

Standard EPC indicators are often expressed as:

```text
EPC = E / A
```

where `E` is annual energy demand and `A` is floor area.

If the floor area changes after an intervention, the EPC value can improve partly because of the changed denominator, not only because the building uses less energy. This app introduces a fixed reference area:

```text
E_ref = E / A_ref
```

This makes before/after indicators more comparable and helps explain the denominator problem in retrofit analysis.

## Files

```text
corrected-epc-streamlit-app/
├── app.py
├── requirements.txt
├── README.md
├── .gitignore
└── .streamlit/
    └── config.toml
```

## Run locally

Install the dependencies:

```bash
pip install -r requirements.txt
```

Run the app:

```bash
streamlit run app.py
```

## Upload to GitHub

Create a new empty repository on GitHub, then run these commands from inside the project folder:

```bash
git init
git add .
git commit -m "Initial commit: corrected EPC Streamlit app"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY-NAME.git
git push -u origin main
```

Replace `YOUR-USERNAME` and `YOUR-REPOSITORY-NAME` with your real GitHub username and repository name.

## Deploy on Streamlit Community Cloud

1. Push this project to GitHub.
2. Go to Streamlit Community Cloud.
3. Select **New app**.
4. Choose your GitHub repository.
5. Set the main file path to:

```text
app.py
```

6. Click **Deploy**.

## Thesis wording

A corrected area-normalized indicator was developed using a fixed reference area to eliminate distortions caused by changes in floor area during retrofit interventions. This allows the real energy reduction to be separated from apparent improvements caused by denominator variation.

## Disclaimer

This tool is a simplified academic support dashboard. It does not replace official EPC/APE or TerMus BIM calculations.
