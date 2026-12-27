# MS-DIAL 5 tutorial
This is the tutorial of MS-DIAL 5 for untargeted mass spec data analysis.

## Prerequisites

- Install Quarto (See https://quarto.org/docs/get-started/)

## Contribution workflow

1. Fork this repo
2. Create a branch
3. Checkout the branch
4. Update the `index.qmd`
5. Open Command Prompt or Powershell and `cd THIS_REPO_FOLDER`
6. Build the website with `quarto preview .`
7. Upload changes by `quarto publish gh-pages`

## Parameter reference

The pages in `parameters` explain every setting of the program. The program can link to an entry by its address, so do not rename a page or an `{#anchor}`. This is why the page Annotation still has the file name `identification.qmd` and anchors with the old word.

- Texts: `parameters/*.qmd`, one entry for each setting.
- Facts (default, tier, method-file key, version): `parameters/parameters.json`. The line under each heading is made from it.
- Figures: `python parameters/make_figures.py` (needs numpy and matplotlib; invented numbers only).
- Test: `quarto render`, then `python parameters/check_parameters.py --site _site`. It checks that every setting has exactly one entry, that all links work and that the marks of the LC-MS table on the first page fit `needed_for` in the list.
