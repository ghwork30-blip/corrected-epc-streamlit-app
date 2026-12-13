# Publish NEFA 3.0 without losing your existing website

**The ZIP has not changed your GitHub repository or deployed the app.** Keep your existing repository and current Streamlit app. Do not delete the live app.

1. Download the current repository as a backup. In GitHub create a new branch named `nefa-v3` from the current deployed branch.
2. Extract the new ZIP locally. It contains files at repository root; `app.py` must be at that root, not inside an extra directory. Keep `.streamlit/config.toml` and `.gitignore`.
3. Test locally if possible: `python -m pip install -r requirements-research.txt`, then `python -m pytest -q` and `python -m streamlit run app.py`. Open Home, Building calculator, La Salle retrofit, Research evidence, Methods & downloads. Test the default example (intensity 15% lower, annual 6.25% higher), all La Salle presets, the zero baseline, annual input mode and downloads.
4. On GitHub select your new branch → Add file → Upload files. Upload the extracted contents, not the ZIP. Existing files of the same name should be replaced. Include the `nefa`, `data`, `docs`, `research`, `scripts`, `tests`, `.streamlit` folders and root files. Dotfiles may be hidden in Finder/Explorer; ensure they are included. Old files not overwritten by browser upload can be left temporarily because the new app does not read them; clean obsolete V2 modules/assets after review. Do not upload raw archives/workbooks or secrets.
5. Review the branch (especially `data/results.json` and the new case CSVs). Optionally test in a separate Streamlit deployment using the test branch. Merge the reviewed branch into the branch used by your existing Streamlit app.
6. In Streamlit Community Cloud, check that the deployment still uses the same repository, branch and `app.py` entry point. Dependency changes may trigger a rebuild. If it does not refresh, review the app logs and use reboot if needed. If an error appears, restore the previous commit rather than delete the website.
7. Verify the live URL, `https://corrected-epc-app.streamlit.app/`, after the deployment. It should display **NEFA 3.0** in the sidebar. Record the deployed version and take genuine screenshots for the thesis. If showing NEFA to your jury, also keep a local/offline backup.

## Git alternative (safe branch, no force push)

Clone your existing repository and create `nefa-v3`. Copy the extracted release over the working directory, preserving `.git` and any private untracked configuration. Review `git status --short` before staging. Stage the new root files and directories explicitly (do not stage private data). Commit and push the branch, then create a pull request and merge it after testing. Do not overwrite credentials or use force push. The application does not require any API keys.

## Known testing boundary

The release was prepared in an environment without Streamlit, and pip could not reach its package registry. The real Streamlit AppTest and browser checks therefore must be performed on your computer or a test deployment. The included headless page-handler checks are not a replacement for them.
