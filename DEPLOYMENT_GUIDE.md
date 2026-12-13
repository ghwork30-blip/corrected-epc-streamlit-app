# Update your existing GitHub / Streamlit app

The ZIP contains files at the repository root, not a new unrelated deployment. Do not delete the original repository. No GitHub or Streamlit settings have been changed by this release.

## 1. Back up

On GitHub, create a backup branch from your current default branch (e.g. `backup-v1`) or keep your original ZIP. For safer testing create an `nefa-v2` branch. Record the current deployed branch and main file from Streamlit's app settings. Keep `app.py` as the entry point.

## 2. Test locally first

Extract the new ZIP to a folder. Follow the README installation commands. Run `python -m pytest -q` (requires pytest) and `python -m streamlit run app.py`. Open all 10 sections; try custom inputs, zero baseline, reference-area options and downloads. See VALIDATION_REPORT.md for checks not yet run here.

## 3. Upload to the existing repository

**Browser method:** on GitHub select your test branch, choose Add file → Upload files. Drag the extracted files AND folders (`nefa`, `data`, `assets`, `docs`, `research`, `scripts`, `tests`, `.streamlit`), and root files including `app.py`, `requirements.txt`, `.gitignore`. Do not upload the ZIP itself. GitHub may hide dotfiles in the OS file chooser; explicitly ensure `.streamlit/config.toml` and `.gitignore` are present. Commit to the test branch. Check that `data/la_salle_verified.csv` and all listed aggregates are actually committed. When ready, open a pull request and merge to your existing deployed branch. Do not add any raw EPC ZIPs/workbooks or secrets.

**Git method (alternative):** clone your existing repo, make a branch and copy the extracted files over it (preserve `.git`, untracked secrets and other unrelated assets). Then:

```bash
git switch -c nefa-v2
git status --short
git add app.py requirements.txt requirements-research.txt README.md CHANGELOG.md DATA_SOURCES.md VALIDATION_REPORT.md DEPLOYMENT_GUIDE.md .gitignore .streamlit/config.toml nefa data assets docs scripts research tests
git diff --cached --stat
git commit -m "Upgrade NEFA geometry-aware assessment platform"
git push -u origin nefa-v2
```

Review and merge the pull request into the currently deployed branch. If you already created the branch, use `git switch nefa-v2` instead. Do not force-push.

## 4. Check existing Streamlit deployment

Open https://share.streamlit.io/ and find your existing app. Streamlit should redeploy on changes to the connected branch; dependency changes can trigger a rebuild. If it does not, review the app logs and use the app's reboot control if available. Keep the same repository/branch entry point and app identity to retain the current URL. The exact UI and account settings can vary. The deployment has not been tested or changed by this package.

Visit https://corrected-epc-app.streamlit.app/ and verify the NEFA 2.0 heading and all modules. If an error appears, inspect logs, revert the release commit or restore the original branch content (do not delete the app).

## 5. Capture real screenshots for your thesis

Once the public app has loaded, open Overview and EPC Interpretation with the La Salle S0→S1 selection, plus Milan and Manchester. Hide the browser's unrelated UI if appropriate, use readable zoom, and capture screenshots with your operating system. Record the actual access date/version. Add only genuine captures; the architecture diagram is not a screenshot. Use `docs/Thesis_NEFA_Subsection.tex` after confirming the deployed functions and uncomment the website link then.
