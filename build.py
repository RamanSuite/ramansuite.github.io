"""Build the RamanSuite website: every page in one layout.

    uv run --with markdown --with beautifulsoup4 python build.py      (from this folder)

What it makes, here beside this file (each route is a folder with an index.html):

  index.html                       the home page, from pages/index.html
  features/, features/<module>/    the overview and one page per module, from FEATURES below
  docs/, docs/<page>.html          the program's own help, read from the app
                                   (python/src/ramansuite_app/resources/help): one source, so when
                                   the help changes, build again. A page in help-overrides/ replaces
                                   the app's page of the same name on the website only.
  tutorials/, examples/            from TUTORIALS and EXAMPLES below
  help/, download/, changelog/,    from pages/*.html: a comment at the top gives the page's path,
  citation/, about/, contact/,     title, description and menu tab
  privacy/, software/, 404.html
  blog/index.html, blog/*.html     from blog/posts/*.md, a Markdown file starting with
                                       ---
                                       title: The post's title
                                       date: 2026-11-28
                                       author: Your name
                                       summary: One or two sentences for the list
                                       ---
                                   then the text. "draft: true" keeps it off the site.
  license/                         from the LICENSE file
  assets/lattice.svg               the decorative lattice behind the page headings

The pages of the earlier site (features.html, help/fit.html, ...) are kept as small pages that
forward to their new address, so old links still work.

The header and footer of every page are partials/layout.html; the look is style.css; site.js adds
the menus, the theme, search and copy buttons (every page reads complete without it). The design
handoff this follows is in development-docs/ (not published).
"""

from __future__ import annotations

import datetime as dt
import html
import json
import math
import re
import shutil
from pathlib import Path

SITE = Path(__file__).resolve().parent
REPO_ROOT = SITE.parent


def _python_app() -> Path:
    """The Python program's folder (its repository): the help, the version, the user guide
    and the license are read from it. RAMANSUITE_PYTHON names it; otherwise the first of
    these, relative to the website, that holds the program."""
    import os
    cands = [os.environ.get("RAMANSUITE_PYTHON", ""), "../../RamanSuite/python", "../RamanSuite-Python",
             "../python"]
    for c in cands:
        if c and (SITE / c / "src" / "ramansuite_app" / "resources" / "release.json").is_file():
            return (SITE / c).resolve()
    raise SystemExit("The Python program was not found: set RAMANSUITE_PYTHON to its folder.")


def _matlab_addon():
    """The MATLAB add-on's folder (its repository), for its release notes: RAMANSUITE_MATLAB
    names it; otherwise the first of these, relative to the website. None if not found."""
    import os
    cands = [os.environ.get("RAMANSUITE_MATLAB", ""), "../MATLAB", "../RamanSuite-Matlab"]
    for c in cands:
        if c and (SITE / c / "RamanApp.m").is_file():
            return (SITE / c).resolve()
    return None


APP = _python_app()
ADDON = _matlab_addon()
APP_RES = APP / "src" / "ramansuite_app" / "resources"
HELP_SRC = APP_RES / "help"
VERSION = json.loads((APP_RES / "release.json").read_text(encoding="utf-8"))["Version"]
# The GitHub repositories: every GitHub link on the site comes from these. The program is the
# Python one ({{gh}}: downloads, issues, releases); the MATLAB add-on has its own ({{matlab}}).
REPO = "RamanSuite/RamanSuite-Python"
GH = f"https://github.com/{REPO}"
MATLAB_GH = "https://github.com/RamanSuite/RamanSuite-Matlab"
ORG_GH = "https://github.com/RamanSuite"       # the GitHub button: the organization ({{org}})
# Questions, ideas and collaboration: one forum for the whole project, the organization's
# discussions ({{discuss}}), not one repository's.
DISCUSS = "https://github.com/orgs/RamanSuite/discussions"
# The program's page in the Microsoft Store ({{store}}), once it is published there. While
# it is empty, everything a page puts between <!--store--> and <!--/store--> is left out.
STORE = "https://apps.microsoft.com/detail/9NM5ZC88095C"
LAYOUT = (SITE / "partials" / "layout.html").read_text(encoding="utf-8")
PRODUCTS = json.loads((SITE / "products.json").read_text(encoding="utf-8"))

# =============================================================================================
# Icons: drawn here, 28 x 28, round strokes in the text colour (currentColor), so they follow
# the theme. Each is a list of SVG elements.
# =============================================================================================
_DOC = "M8 3.5h8.5l5 5V23a1.5 1.5 0 0 1-1.5 1.5H8A1.5 1.5 0 0 1 6.5 23V5A1.5 1.5 0 0 1 8 3.5zM16.5 3.5v5h5"
ICONS: dict[str, str] = {
    "spectrum": '<path d="M3 18h3.5l2-4 2 6 3-14 3.2 14 2-7 1.8 5H25"/>',
    "folder": '<path d="M3.5 8.5a2 2 0 0 1 2-2h5l2.2 2.5h9.8a2 2 0 0 1 2 2V20a2 2 0 0 1-2 2h-17a2 2 0 0 1-2-2z"/>'
              '<path d="M3.5 12.5h21"/>',
    "process": '<path d="M3 14h5l2.5-5 3 10 2.5-8 2 3h7"/>',
    "fit": '<path d="M3 21.5c4.5 0 5.8-1.4 7.2-6.5S12.4 6 14 6s2.4 4 3.8 9 2.7 6.5 7.2 6.5"/>',
    "analysis": '<path d="M4 4v19.5h20"/><path d="M9 19.5v-6M13 19.5v-10M17 19.5v-4.5M21 19.5V8"/>',
    "report": f'<path d="{_DOC}"/><path d="M10 13.5h8M10 17h8M10 20.5h5"/>',
    "book": '<path d="M14 7.5c-2.6-2-6-2.6-9.5-2v15c3.5-.6 6.9 0 9.5 2 2.6-2 6-2.6 9.5-2v-15c-3.5-.6-6.9 0-9.5 2z"/>'
            '<path d="M14 7.5v15"/>',
    "video": '<rect x="4" y="5.5" width="20" height="17" rx="2.5"/><path d="M12 10.5v7l6-3.5z"/>',
    "flask": '<path d="M10.5 4h7M12 4v7.2L5.6 21.8A1.6 1.6 0 0 0 7 24.3h14a1.6 1.6 0 0 0 1.4-2.5L16 11.2V4"/>'
             '<path d="M8.6 17.5h10.8"/>',
    "help": '<circle cx="14" cy="14" r="10.5"/><path d="M10.9 11.1a3.3 3.3 0 0 1 6.4 1.1c0 2.3-3.3 2.8-3.3 4.9"/>'
            '<path d="M14 20.6v.2"/>',
    "download": '<path d="M14 4v13.5M8.5 12 14 17.5 19.5 12M5 19.5V23h18v-3.5"/>',
    "search": '<circle cx="12.5" cy="12.5" r="7.5"/><path d="m18 18 6 6"/>',
    "arrow": '<path d="M4 14h19.5M17 7.5l6.5 6.5-6.5 6.5"/>',
    "chevron": '<path d="m11 6.5 7.5 7.5-7.5 7.5"/>',
    "chevron-down": '<path d="m6.5 11 7.5 7.5 7.5-7.5"/>',
    "home": '<path d="M4 13.5 14 5l10 8.5"/><path d="M7 11.2v12.3h14V11.2M12 23.5v-7h4v7"/>',
    "cube": '<path d="m14 3.5 9.5 5.3v10.4L14 24.5l-9.5-5.3V8.8z"/><path d="M4.5 8.8 14 14l9.5-5.2M14 14v10.5"/>',
    "polarization": '<path d="M3 8h3.5c5.5 0 9 12 14.5 12H24M3 20h3.5C12 20 15.5 8 21 8H24"/>'
                    '<path d="m21 5 3 3-3 3M21 17l3 3-3 3"/>',
    "temperature": '<path d="M11 5.8a3 3 0 0 1 6 0v10.8a5.2 5.2 0 1 1-6 0z"/><path d="M14 10.5v9"/>'
                   '<circle cx="14" cy="20.4" r="1.9"/>',
    "layers": '<path d="M14 4 3.5 9.5 14 15l10.5-5.5z"/><path d="m3.5 14 10.5 5.5L24.5 14M3.5 18.5 14 24l10.5-5.5"/>',
    "code": '<path d="m10 8-6 6 6 6M18 8l6 6-6 6M16 5l-4 18"/>',
    "bug": '<path d="M10 11a4 4 0 0 1 8 0v6a4 4 0 0 1-8 0z"/><path d="M14 11v10M10 14H5M18 14h5M10 19H5.5M18 19h4.5'
           'M11 7.2 9 4.5M17 7.2l2-2.7M10.5 10h7"/>',
    "mail": '<rect x="4" y="6.5" width="20" height="15" rx="2"/><path d="m4.5 7.5 9.5 7.5 9.5-7.5"/>',
    "quote": '<path d="M6 21v-6.3c0-4.3 2-7 5-8.2M6 14.7h5V21H6zM16 21v-6.3c0-4.3 2-7 5-8.2M16 14.7h5V21h-5z"/>',
    "clock": '<circle cx="14" cy="14" r="10.5"/><path d="M14 8v6l4.2 2.6"/>',
    "check": '<path d="m5 14.5 6 6L23 8"/>',
    "sun": '<circle cx="14" cy="14" r="4.5"/><path d="M14 3v2.5M14 22.5V25M3 14h2.5M22.5 14H25M6.2 6.2 8 8M20 20l1.8 1.8'
           'M6.2 21.8 8 20M20 8l1.8-1.8"/>',
    "moon": '<path d="M22.5 16.6A9.5 9.5 0 0 1 11.4 5.5a9.5 9.5 0 1 0 11.1 11.1z"/>',
    "sepia": '<path d="M5 5.5h11.5a3.5 3.5 0 0 1 3.5 3.5v14H8.5A3.5 3.5 0 0 1 5 19.5z"/><path d="M20 9h3v14h-3M9 10.5h7M9 14h7"/>',
    "menu": '<path d="M4 8h20M4 14h20M4 20h20"/>',
    "close": '<path d="m7 7 14 14M21 7 7 21"/>',
    "copy": '<rect x="10" y="10" width="13" height="13" rx="2"/><path d="M6 18V7a2 2 0 0 1 2-2h10"/>',
    "filter": '<path d="M4 5h20l-7.8 9.2V22l-4.4 2V14.2z"/>',
    "file": f'<path d="{_DOC}"/>',
    "shield": '<path d="M14 3.5 23 7v6.5c0 5.6-3.8 9.5-9 11-5.2-1.5-9-5.4-9-11V7z"/><path d="m9.8 14 3 3 5.7-6"/>',
    "info": '<circle cx="14" cy="14" r="10.5"/><path d="M14 12.5v7M14 8.6v.2"/>',
    "bell": '<path d="M7.5 19.5V13a6.5 6.5 0 0 1 13 0v6.5l2 2.5h-17z"/><path d="M11.5 22a2.5 2.5 0 0 0 5 0"/>',
    "external": '<path d="M16 4.5h7.5V12M23 5l-10 10M20 16v6a1.5 1.5 0 0 1-1.5 1.5h-12A1.5 1.5 0 0 1 5 22V10a1.5 1.5 0 0 1 1.5-1.5H12"/>',
    "background": '<path d="M3 19c4.5 0 5.5-9 8.5-9s4 6 6.5 6 3-3.5 7-3.5"/><path d="M3 23h22" stroke-dasharray="2.2 2.6"/>',
    "windows": '<rect x="4.5" y="4.5" width="19" height="19" rx="2"/><path d="M14 4.5v19M4.5 14h19"/>',
    "apple": '<path d="M14 9.5c-1.6-1.2-3.6-1.6-5.2-.8-2.6 1.3-3.4 4.8-2.4 8.2 1 3.4 3.4 6.6 5.6 6.6 1 0 1.4-.6 '
             '2-.6s1 .6 2 .6c2.2 0 4.6-3.2 5.6-6.6 1-3.4.2-6.9-2.4-8.2-1.6-.8-3.6-.4-5.2.8z"/>'
             '<path d="M14 9.5c0-2.6 1.4-4.6 3.6-5"/>',
    "linux": '<rect x="4" y="5.5" width="20" height="17" rx="2"/><path d="M8.5 11l3.5 3-3.5 3M14 18h5.5"/>',
    "plugin": '<path d="M5.5 9.5h4.5a2.5 2.5 0 1 1 5 0h4.5v4.5a2.5 2.5 0 1 1 0 5v4.5h-14v-4.5a2.5 2.5 0 1 0 '
              '0-5z"/>',
}


def icon(name: str, size: int = 24, cls: str = "ic") -> str:
    return (f'<svg class="{cls}" width="{size}" height="{size}" viewBox="0 0 28 28" fill="none" '
            f'stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" '
            f'aria-hidden="true" focusable="false">{ICONS[name]}</svg>')


# =============================================================================================
# What the site says about the program. Every fact here is from the program and its help.
# =============================================================================================
STAGES = [  # the seven stages, as on the program's rail
    ("Data", "folder", "Read a folder of spectra"),
    ("Correct", "process", "Dark, calibration, Bose"),
    ("Fit", "fit", "Line shapes and errors"),
    ("Peaks", "temperature", "Every peak, every spectrum"),
    ("Physics", "cube", "Anharmonic decay"),
    ("Figures", "analysis", "Journal figures"),
    ("Report", "report", "The draft, in LaTeX"),
]

FEATURES = [
    dict(slug="spectral-processing", icon="process", title="Spectral processing",
         strip="Calibration, baseline, Bose",
         card="Read a whole series at once, then dark subtraction, calibration, filter response, baseline "
              "and Bose correction.",
         head="From raw counts to corrected spectra",
         lead="Read a whole series at once, say what each spectrum is, then correct the instrument step by "
              "step, each step a new version of the data.",
         stage="1 Data and 2 Correct", shot="2_correct.webp",
         alt="The Correct stage of RamanSuite: the chain of corrections and the spectra they produce.",
         facts=[("Reads", "Text files of two or more columns: .txt, .csv, .dat, .asc, .prn, .tsv, .xy"),
                ("Variables", "Temperature, pressure, field, doping or your own, read from each file name"),
                ("Corrections", "Dark, wavenumber calibration, filter response, baseline, Bose factor"),
                ("Keeps", "The chain of corrections, written with the data")],
         items=[("A folder at a time", "Every spectrum in a folder, by a pattern, sub-folders too; spectra on "
                 "different grids put on one.", "1 Data › Scan folder"),
                ("Variables from file names", "Temperature, pressure, field, doping or your own variable, read "
                 "from each name by rules you can edit.", "1 Data › Metadata rules…"),
                ("Measurement conditions", "Laser, grating, objective, power, time: kept with the project and "
                 "written into the report.", "1 Data › Measurement conditions…"),
                ("Dark subtraction", "A dark reference picked from the files, subtracted, negatives clipped if "
                 "you ask.", "2 Correct › Dark"),
                ("Wavenumber calibration", "Against a standard line such as silicon, its shape fitted for the "
                 "centre.", "2 Correct › Calibration"),
                ("Instrument response", "Filter correction from a white-light spectrum and its dark.",
                 "2 Correct › Filter"),
                ("Baseline", "A fluorescence background removed, by the method and range you choose.",
                 "2 Correct › Baseline"),
                ("Bose correction", "The Bose-Einstein thermal factor divided out, each spectrum at its own "
                 "temperature.", "2 Correct › Bose")],
         docs=["data", "correct", "cleaning", "variables"]),
    dict(slug="peak-fitting", icon="fit", title="Peak fitting",
         strip="Voigt, Fano, DHO, constraints",
         card="Lorentzian, Voigt, Fano, DHO and more, with bounds, ties and real error bars, for one spectrum "
              "or the whole series.",
         head="Fit spectra with physical context",
         lead="Line-shape fitting with real error bars: the measured spectrum, the model's components and the "
              "residual together, for one spectrum or the whole series.",
         stage="3 Fit", shot="3_fit.webp",
         alt="The Fit stage of RamanSuite: a spectrum at 10 K fitted with two Lorentzian peaks on a linear "
             "background, with the residual below and the parameter tables.",
         facts=[("Peaks", "Lorentzian, Gaussian, Voigt, pseudo-Voigt, Fano, DHO, Breit-Wigner"),
                ("Backgrounds", "Constant to cubic, MFL, power laws, continua, or your own formula"),
                ("Solver", "Bounded nonlinear least squares; weights none, Poisson or inverse"),
                ("Outputs", "Standard errors, confidence intervals, correlations, R², χ²ᵣ, AIC, BIC")],
         items=[("Build the model", "Peaks on a background, added from the library; auto-model and seed from "
                 "data to begin.", "3 Fit › Model"),
                ("Your own components", "Write f(x) as a formula; every symbol but x becomes a parameter.",
                 "3 Fit › New component…"),
                ("Bounds, ties and fixed values", "Per parameter, in the tables or by dragging peaks and their "
                 "bounds on the plot.", "3 Fit › Parameters"),
                ("Fit the series", "Fit all in batch order, each spectrum seeded from the last.",
                 "3 Fit › Fit all"),
                ("The background on its own", "Fitted with the peaks masked, or through points you place; "
                 "models compared by AIC.", "3 Fit › Background tool…"),
                ("Snapshots and the fit tree", "Save a model, compare two side by side, go back.",
                 "3 Fit › Snapshots")],
         docs=["fit", "shapes", "fitting", "extending"]),
    dict(slug="guided-optimisation", icon="check", title="Guided optimisation", extra=True,
         strip="Each peak first, then all",
         card="Fit each peak on its own first, then the whole spectrum. Starts, bounds and restarts that take a "
              "crowded fit to a good answer, quickly.",
         head="Fits that converge, even when peaks crowd",
         lead="Everything that makes a hard fit easy: each peak fitted on its own before the full fit, starting "
              "values and bounds read from the data, restarts from perturbed starts, and a series seeded "
              "spectrum by spectrum.",
         stage="3 Fit", shot="3_fit.webp",
         alt="The Fit stage of RamanSuite: the Fit this peak and Each peak buttons above the parameter tables, "
             "with the fitted spectrum and its residual.",
         facts=[("Each peak first", "Every peak fitted alone over its own stretch, strongest first, the rest held"),
                ("Starts", "Auto-model and Seed from data place and size every peak from the spectrum"),
                ("Bounds", "Read from each peak in the data before every fit: tight when sharp, wide when broad"),
                ("Restarts", "The fit repeated from perturbed starts, the best kept, across several cores")],
         items=[("Fit this peak", "Only the selected peak, over about 3 FWHM either side, with every other peak and "
                 "the background held as they are.", "3 Fit › Fit this peak"),
                ("Each peak", "Every peak in turn, strongest first. The values found become the start values; Fit "
                 "spectrum then fits everything from there.", "3 Fit › Each peak"),
                ("Auto-model and Seed from data", "Peaks found and placed for you, or every peak's values started "
                 "again from the spectrum on screen.", "3 Fit › Auto-model · Seed from data"),
                ("Bounds from the data", "Before every fit each peak is measured (its maximum, the floor under it, "
                 "its half-height points) and bounded from that.", "Fit options › Bounds: auto (data)"),
                ("Restarts and refine", "Repeated from perturbed starts with the best kept; then up to three passes "
                 "that ease open any bound a parameter is resting on.", "Fit options › Restarts · refine"),
                ("Seeded across the series", "In a batch, each spectrum starts from its neighbour's solution: the "
                 "right start for a smooth series.", "Fit options › Seed"),
                ("Drag peaks into place", "Press on a peak and drag: sideways moves its centre, up and down its "
                 "height, and the table follows.", "3 Fit › drag peaks"),
                ("Stop at any time", "Stop ends a run at once and keeps nothing from it: the model is as it was.",
                 "3 Fit › Stop")],
         soon="A sliding-window fit, fitting the open spectrum window by window across its range.",
         docs=["fit", "fitting"]),
    dict(slug="background-modelling", icon="background", title="Background modelling", extra=True,
         strip="Masked data or your points",
         card="The background modelled on its own: through the data with the peaks masked or through points you "
              "place, every shape ranked by AIC, then sent to the fit.",
         head="Get the background right first",
         lead="A window of its own for the background: choose what it is fitted to, build it from a library of "
              "shapes, compare them all by AIC, and send the best one to the main fit.",
         stage="3 Fit › Background tool", shot="w_background.webp",
         alt="The background tool: what counts as background (the data, with the peaks masked), the model and its "
             "parameters, and the spectrum with its background points and the residual below.",
         facts=[("Fit to", "The data with the peaks masked, a curve through points you place, or the data under it"),
                ("Shapes", "Every background and continuum shape, a sloppy Gaussian, or your own formula"),
                ("Compare", "Every shape fitted to the same points, alone and with a constant, ranked by AIC"),
                ("Conditions", "Each term kept positive, or the whole background kept under the data")],
         items=[("Peaks masked for you", "Each found peak and a few FWHM around it left out, plus any ranges you "
                 "type.", "Background tool › Fit to"),
                ("Points you place", "Click where the background is: a smooth curve is drawn through the points "
                 "and the model is fitted to it.", "Background tool › Place points"),
                ("Compare models", "Every background and continuum shape fitted to the same points and ranked by "
                 "AIC.", "Background tool › Compare models"),
                ("Honest conditions", "Each term kept positive, or the background kept under the data, within its "
                 "noise.", "Background tool › Condition"),
                ("Send to the fit", "The chosen model replaces the main model's background, values and bounds "
                 "included; hold it fixed while the peaks are fitted on top.", "Background tool › Send to the fit"),
                ("The residual beside it", "Data minus model under the plot, so a wrong shape shows at once.",
                 "Background tool")],
         docs=["fit", "shapes"]),
    dict(slug="snapshots-comparison", icon="copy", title="Snapshots and comparison", extra=True,
         strip="Keep, compare, go back",
         card="Keep a model, try another, and compare them side by side: curves, R², RMSE, AIC and every "
              "parameter. Go back whenever you like.",
         head="Try a model, compare, go back",
         lead="Snapshots keep a fit exactly as it is, Compare lays several side by side on the same spectrum, and "
              "the fit tree shows how each model led to the next. Every comparison comes with its numbers.",
         stage="3 Fit › Snapshots", shot="w_snapshots.webp",
         alt="The Snapshots window: a saved model listed with its R², its curve drawn over the spectrum, and the "
             "fit quality and every peak parameter side by side.",
         facts=[("Snapshot", "Shapes, values, bounds, background, range, rule and weights, under a name"),
                ("Compare", "Curves on the same spectrum, with R², RMSE, AIC and every parameter"),
                ("Fit tree", "The final fit as the root and each snapshot a branch; components used or left out"),
                ("Also ranked", "Background shapes, and three- against four-phonon decay, by AIC")],
         items=[("Save current", "The model as it is, under a name you give it.", "3 Fit › Snapshots"),
                ("Restore and undo", "Bring back any snapshot, or undo the last fit.", "Snapshots › Restore"),
                ("Side by side", "Select several and compare their curves on this spectrum, with R², RMSE, AIC and "
                 "every parameter.", "Snapshots › Compare"),
                ("The fit tree", "The final fit and its snapshots as a tree: tick which components count, and "
                 "preview the physics from them.", "3 Fit › Fit tree"),
                ("Let the data decide", "Background shapes, and three- against four-phonon anharmonic decay, "
                 "compared by AIC.", "Background tool · 5 Physics")],
         docs=["fit", "fitting", "physics"]),
    dict(slug="peak-tracking", icon="temperature", title="Temperature analysis",
         strip="ω(T), Γ(T), area, any variable",
         card="Centre, FWHM, area and height of every peak against temperature, pressure or your own "
              "variable, with error bars from the fits.",
         head="Follow every peak across the series",
         lead="Peak position, linewidth, area and height against temperature, pressure, field or a variable "
              "of your own, carried from each fit with its uncertainty.",
         stage="4 Peaks", shot="4_peaks.webp",
         alt="The Peaks stage of RamanSuite: a peak parameter plotted against temperature with error bars.",
         facts=[("Quantities", "Centre, FWHM, height, area and relative intensity of each peak"),
                ("Against", "Temperature, pressure, field, doping or your own variable"),
                ("Errors", "From each fit's covariance, shown as error bars"),
                ("Export", "Columns for Origin or Excel, or a file")],
         items=[("Peak parameters against any variable", "Centre, FWHM, area and height against temperature, "
                 "pressure or your own variable.", "4 Peaks › Plot"),
                ("Relative values", "Any quantity relative to another peak or to its first value.",
                 "4 Peaks › relative to"),
                ("Error bars from the fit", "Uncertainties carried from each fit, shown as error bars.",
                 "4 Peaks › error bars"),
                ("Copy and export", "The table as columns for Origin or Excel, or exported to a file.",
                 "4 Peaks › Copy · Export…")],
         docs=["peaks", "variables"]),
    dict(slug="phonon-physics", icon="cube", title="Phonon physics",
         strip="Klemens, Balkanski, spectral weight",
         card="Klemens and Balkanski anharmonic decay, the spectral weight of a band, and any model of your "
              "own on the tracked peaks.",
         head="From peak trends to physical insight",
         lead="Models fitted to the tracked peaks: anharmonic phonon decay for a peak's shift and width, the "
              "spectral weight of a band, and any formula of your own.",
         stage="5 Physics", shot="5_physics.webp",
         alt="The Physics stage of RamanSuite: an anharmonic decay model fitted to a peak's position "
             "against temperature.",
         facts=[("Decay models", "Klemens three-phonon and Balkanski four-phonon decay, compared by AIC"),
                ("Spectral weight", "The integrated area of any band across the series"),
                ("Your analysis", "Power laws, order parameters, or your own formula on any table"),
                ("Weights", "The uncertainty of each peak fit")],
         items=[("Klemens anharmonic decay", "A phonon's shift and width against temperature, with three- or "
                 "four-phonon decay, weighted by the fit errors.", "5 Physics › Klemens"),
                ("Spectral weight", "The area of a band across the series.", "5 Physics › Spectral weight"),
                ("Your analysis", "Any model on any table: power laws, order parameters, your own formula.",
                 "5 Physics › Your analysis"),
                ("The models explained", "Anharmonic decay, order parameters, Landau theory and spin-phonon "
                 "coupling, with references.", "Help › Physics models")],
         caveat="These are models fitted to measured peak parameters. RamanSuite does not calculate phonons "
                "from first principles.",
         docs=["physics", "models"]),
    dict(slug="figures", icon="analysis", title="Publication figures",
         strip="Panels, stacks, colour maps",
         card="Spectra, peak parameters and fits as journal figures: panels, stacks and colour maps, with "
              "every style choice kept.",
         head="Figures ready for the journal",
         lead="Publication figures from the same data, redrawn as you change them and saved with the numbers "
              "behind them.",
         stage="6 Figures", shot="6_figures.webp",
         alt="The Figures stage of RamanSuite: a figure being styled, with its settings beside the preview.",
         facts=[("Plots", "Spectra, peak parameters against a variable, a fit with its components"),
                ("Layouts", "Panels, stacks and colour maps"),
                ("Style", "Fonts, lines, colours and ticks, kept as a reusable style"),
                ("Export", "Sized for a column or the page, with a caption, saved in the project")],
         items=[("What to plot", "Spectra, peak parameters against a variable, one fit with its components, or "
                 "a plot from Physics or Peaks.", "6 Figures › Data"),
                ("Layout and style", "Panels, stacks and colour maps; fonts, lines, colours and ticks, kept as a "
                 "style.", "6 Figures › Layout · Style"),
                ("Labels and legend", "Axis labels, legend and text, with symbols set the way a journal prints "
                 "them.", "6 Figures › Text"),
                ("Export", "Size for a column or the page, resolution and formats; saved with a caption.",
                 "6 Figures › Export")],
         docs=["figures"]),
    dict(slug="reporting", icon="layers", title="Reproducible workflow",
         strip="From data to a written report",
         card="A project that records every step, and a draft report written from it, edited block by block "
              "or as LaTeX.",
         head="An analysis you can retrace",
         lead="One folder per analysis, saved stage by stage with its history, and a report drafted from it: "
              "title page, conditions, model, results and figures.",
         stage="7 Report and the project", shot="7_report.webp",
         alt="The Report stage of RamanSuite: the draft report, block by block.",
         facts=[("Project", "One folder per analysis, a sub-folder per stage, with backups"),
                ("History", "What was done, when and to which data, on a timeline"),
                ("Report", "Sections, equations, figures, tables and references"),
                ("Publish", "A PDF typeset by LaTeX, or a page with the equations typeset")],
         items=[("The draft", "Title page, conditions, model, results and figures, written from the project.",
                 "7 Report › Start"),
                ("Edit block by block", "Sections, text, equations, figures, tables and references.",
                 "7 Report › Edit"),
                ("LaTeX source", "The source itself, to edit or take to Overleaf.", "7 Report › LaTeX"),
                ("Projects", "One folder per analysis, a sub-folder per stage, saved stage by stage, with "
                 "backups.", "File › New project…"),
                ("Session log", "What was done, when, and to which data, on a timeline.", "Status bar › Log")],
         docs=["report", "projects"]),
]

TUTORIALS = [  # each is a page of the help, written step by step
    ("tour", "folder", "Your first analysis", "From a folder of spectra to a fitted series, the whole way "
     "through once.", "beginner", "Getting started"),
    ("data", "spectrum", "Read a series", "Scan a folder, read each spectrum's temperature from its name, "
     "and take a first look.", "beginner", "1 Data"),
    ("correct", "process", "Correct the instrument", "Dark, calibration, filter, baseline and Bose, one step "
     "at a time.", "beginner", "2 Correct"),
    ("fit", "fit", "Fit a spectrum, then the series", "Build a model, fit one spectrum, then every spectrum in "
     "order.", "intermediate", "3 Fit"),
    ("fitting", "check", "Judge a fit", "Residuals, standard errors, AIC, and parameters held at a bound.",
     "intermediate", "In depth"),
    ("peaks", "temperature", "Track peaks across temperature", "Centre, width and area of each peak against "
     "the variable, with error bars.", "intermediate", "4 Peaks"),
    ("physics", "cube", "Fit an anharmonic model", "Klemens and Balkanski decay fitted to a peak's shift and "
     "width.", "advanced", "5 Physics"),
    ("figures", "analysis", "Make figures for a paper", "Layout, style, labels and export, saved with the "
     "project.", "intermediate", "6 Figures"),
    ("report", "report", "Write the report", "A draft from the analysis, edited and published as a PDF.",
     "beginner", "7 Report"),
    ("extending", "code", "Add your own line shape", "Write a component as a formula, or a reader for your "
     "instrument's files.", "advanced", "In depth"),
]

EXAMPLES = [
    dict(kind="synthetic", icon="spectrum", title="Synthetic temperature series",
         text="A series generated from the forward model with known phonon constants, put through the "
              "correction chain and the fits, and compared with what was planted.",
         rows=[("Data", "Generated by the script; nothing to download"),
               ("Expected output", "Planted and recovered ω₀, C₃, Γ₀, Γ₃ with errors and pulls, as CSV"),
               ("Where", "MATLAB/examples/synthetic in the source")],
         status="Synthetic · included in the source"),
    dict(kind="experimental", icon="temperature", title="Measured TbFeO₃ series",
         text="A measured TbFeO₃ series taken from raw counts to ω(T), Γ(T) and the spectral weight, shown "
              "beside the magnetic susceptibility.",
         rows=[("Data", "https://doi.org/10.5281/zenodo.25659827"),
               ("Holds", "The raw spectra and the complete project folder"),
               ("Expected output", "ω(T), Γ(T) and the spectral weight of the tracked phonons"),
               ("Where", "MATLAB/examples/TbFeO3 in the source")],
         status="Experimental · data on Zenodo", href="https://doi.org/10.5281/zenodo.25659827"),
]


# =============================================================================================
# Pages
# =============================================================================================
def root_of(rel: str) -> str:
    """The way back to the site's top from the file REL ("docs/fit.html" -> "../")."""
    return "../" * rel.count("/")


def dd_links(items, root: str) -> str:
    return "".join(f'<a href="{root}{href}">{icon(ic, 18)}<span>{html.escape(t)}</span></a>'
                   for href, ic, t in items)


def nav_menus(root: str) -> dict:
    return {
        "dd_features": dd_links([(f"features/{f['slug']}/", f["icon"], f["title"]) for f in FEATURES]
                                + [("features/", "arrow", "All features")], root),
        "dd_docs": dd_links([("docs/start.html", "download", "Installing and starting"),
                             ("docs/tour.html", "folder", "Your first analysis"),
                             ("docs/fit.html", "fit", "Fitting"),
                             ("docs/shapes.html", "spectrum", "Line shapes and backgrounds"),
                             ("docs/models.html", "cube", "Physics models"),
                             ("docs/", "book", "All documentation")], root),
        "dd_help": dd_links([("help/", "help", "Help and FAQ"),
                             ("docs/troubleshooting.html", "info", "Common problems"),
                             ("contact/", "mail", "Contact and collaborate"),
                             ("changelog/", "clock", "What's new"),
                             ("citation/", "quote", "Cite RamanSuite")], root),
    }


def expand(text: str, root: str) -> str:
    """The placeholders a page may use: {{root}}, {{version}}, {{gh}}, {{matlab}}, {{discuss}}, {{icon:name}},
    {{icon:name:32}}."""
    text = re.sub(r"<!--store-->(.*?)<!--/store-->", (lambda m: m.group(1)) if STORE else "", text, flags=re.S)
    text = re.sub(r"\{\{icon:([\w-]+)(?::(\d+))?\}\}",
                  lambda m: icon(m.group(1), int(m.group(2) or 24)), text)
    return (text.replace("{{root}}", root).replace("{{version}}", VERSION)
                .replace("{{gh}}", GH).replace("{{repo}}", REPO).replace("{{matlab}}", MATLAB_GH).replace("{{org}}", ORG_GH)
                .replace("{{discuss}}", DISCUSS).replace("{{store}}", STORE))


def fingerprint(name: str) -> str:
    """A short hash of a file's contents, put on its link so a browser fetches it again once it changes."""
    import hashlib
    return hashlib.sha1((SITE / name).read_bytes()).hexdigest()[:10]


def splash_icon() -> str:
    """The app icon for the loading screen, written into the page so it shows before anything downloads."""
    import base64
    return "data:image/png;base64," + base64.b64encode((SITE / "assets" / "favicon.png").read_bytes()).decode()


def render(content: str, *, title: str, description: str, nav: str, rel: str) -> str:
    root = root_of(rel)
    out = (LAYOUT.replace("{{v_css}}", fingerprint("style.css")).replace("{{v_js}}", fingerprint("site.js"))
                 .replace("{{splash_icon}}", splash_icon()))
    for k, v in nav_menus(root).items():
        out = out.replace("{{" + k + "}}", v)
    for k, v in (("title", html.escape(title)), ("description", html.escape(description)),
                 ("nav", nav or "none"), ("content", content), ("year", str(dt.date.today().year)),
                 ("more_software", more_software(root))):
        out = out.replace("{{" + k + "}}", v)
    out = expand(out, root)
    return out.replace(f'data-nav="{nav}"', f'data-nav="{nav}" aria-current="page"') if nav else out


def write(rel: str, text: str) -> None:
    path = SITE / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    print("  ", rel)


def head(eyebrow: str, title: str, lede: str, crumbs: str = "", extra: str = "") -> str:
    """The heading of a page: the small label, the serif title, one line under it; the lattice behind."""
    return (f'<section class="page-head"><div class="wrap">{crumbs}'
            f'<p class="eyebrow">{eyebrow}</p><h1>{title}</h1><p class="lede">{lede}</p>{extra}</div></section>')


def crumbs(*parts) -> str:
    """Breadcrumbs: (label, href) pairs, the last one the current page (no href)."""
    out = []
    for i, (label, href) in enumerate(parts):
        if href and i < len(parts) - 1:
            out.append(f'<li><a href="{href}">{html.escape(label)}</a></li>')
        else:
            out.append(f'<li aria-current="page">{html.escape(label)}</li>')
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{"".join(out)}</ol></nav>'


def card(href: str, ic: str, title: str, text: str, action: str, cls: str = "") -> str:
    return (f'<a class="card {cls}" href="{href}"><span class="card-top">{icon(ic, 30)}'
            f'<span class="card-title">{html.escape(title)}</span></span>'
            f'<span class="card-text">{html.escape(text)}</span>'
            f'<span class="card-act">{html.escape(action)}{icon("chevron", 18)}</span></a>')


def meta_of(text: str) -> tuple[dict, str]:
    """The <!-- key: value --> block at the top of a page, and the rest."""
    m = re.match(r"\s*<!--(.*?)-->\s*", text, re.S)
    if not m:
        return {}, text
    meta = {}
    for line in m.group(1).strip().splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return meta, text[m.end():]


def more_software(root: str) -> str:
    return "".join(f'<a href="{p["link"] or root + "software/"}">{html.escape(p["name"])}</a>'
                   for p in PRODUCTS if not p.get("this"))


# ---------------------------------------------------------------------------------------------
def blog_posts() -> list[dict]:
    try:
        import markdown
    except ImportError:
        raise SystemExit("The blog needs the markdown package: uv run --with markdown python build.py")
    posts = []
    for f in sorted((SITE / "blog" / "posts").glob("*.md")):
        text = f.read_text(encoding="utf-8")
        meta, body = {}, text
        m = re.match(r"---\s*\n(.*?)\n---\s*\n", text, re.S)
        if m:
            for line in m.group(1).splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip().lower()] = v.strip()
            body = text[m.end():]
        if meta.get("draft", "").lower() in ("true", "yes", "1"):
            continue
        posts.append(dict(slug=f.stem, date=dt.date.fromisoformat(meta.get("date", "2026-01-01")),
                          title=meta.get("title", f.stem), author=meta.get("author", ""),
                          summary=meta.get("summary", ""),
                          html=markdown.markdown(body, extensions=["extra", "sane_lists", "toc"])))
    posts.sort(key=lambda p: p["date"], reverse=True)
    return posts


def page_blocks(root: str, posts: list[dict]) -> dict:
    """The generated parts the hand-written pages place with {{name}}."""
    strip = "".join(
        f'<a class="cap" href="{root}features/{f["slug"]}/">{icon(f["icon"], 30)}<span><b>{f["title"]}</b>'
        f'<small>{html.escape(f["strip"])}</small></span></a>' for f in FEATURES if not f.get("extra"))
    flow = "".join(
        f'<li><span class="step-ic">{icon(ic, 26)}</span><span><b>{i}. {name}</b><small>{html.escape(t)}</small>'
        f'</span></li>' for i, (name, ic, t) in enumerate(STAGES, 1))
    resources = "".join([
        card(f"{root}docs/", "book", "Documentation", "The help that comes with the program: every stage, "
             "line shape and model.", "Open the docs", "tint-blue"),
        card(f"{root}tutorials/", "video", "Tutorials", "Step-by-step guides for the common analysis tasks.",
             "Start a tutorial", "tint-green"),
        card(f"{root}examples/", "flask", "Examples", "Worked series, synthetic and measured, with what to "
             "expect.", "See the examples", "tint-amber"),
        card(f"{root}help/", "help", "Help and FAQ", "Common questions, problems, and how to reach us.",
             "Get help", "tint-violet")])
    # the news: the blog posts, and each repository's newest release (from its changelog) unless a
    # post already announces that version
    items = [(p["date"], p["title"], f'{root}blog/{p["slug"]}.html') for p in posts]
    for label, folder, anchor in (("RamanSuite", APP, "program-notes"), ("MATLAB add-on", ADDON, "matlab-notes")):
        v, when = _newest_release(folder)
        announced = label == "RamanSuite" and any(v in p["title"] for p in posts)
        if v and when and not announced:
            items.append((when, f"{label} {v} released", f"{root}changelog/#{anchor}"))
    items.sort(key=lambda it: it[0], reverse=True)
    news = "".join(
        f'<li><span class="pill">{html.escape(d.strftime("%b %Y"))}</span>'
        f'<a href="{href}">{html.escape(title)}</a></li>' for d, title, href in items[:3]
    ) or '<li class="muted">No news yet.</li>'
    aids = "".join(
        f'<a class="aid" href="{root}features/{f["slug"]}/"><span class="aid-ic">{icon(f["icon"], 26)}</span>'
        f'<b>{html.escape(f["title"])}</b><span>{html.escape(f["card"])}</span>'
        f'<em>See how {icon("arrow", 16)}</em></a>' for f in FEATURES if f.get("extra"))
    feature_cards = "".join(card(f"{root}features/{f['slug']}/", f["icon"], f["title"], f["card"],
                                 f"Explore {f['title'].lower()}") for f in FEATURES)
    entries, versions = changelog_blocks()
    return {"capabilities": strip, "workflow": flow, "resources": resources, "news": news,
            "feature_cards": feature_cards, "products_cards": products_cards(root), "hero_art": hero_art(root), "fitting_aids": aids,
            "changelog_entries": entries, "changelog_versions": versions}


def _newest_release(folder):
    """The version and date of the first "## <version> · <date>" section of a repository's
    docs/CHANGELOG.md, or ("", None)."""
    f = folder / "docs" / "CHANGELOG.md" if folder else None
    m = re.search(r"(?m)^##[ \t]+(.+?)[ \t]*$", f.read_text(encoding="utf-8")) if f and f.is_file() else None
    if not m:
        return "", None
    version, _, when = (x.strip() for x in m.group(1).partition("·"))
    try:
        return version, dt.datetime.strptime(when, "%d %B %Y").date()
    except ValueError:
        return version, None


def _release_notes(folder, title: str, prefix: str) -> tuple[list[str], list[str]]:
    """One repository's release notes, from its docs/CHANGELOG.md: one entry per
    "## <version> · <date>" section (its bullets and ### headings as they are), newest
    first, and the list of its versions."""
    import markdown
    f = folder / "docs" / "CHANGELOG.md" if folder else None
    text = f.read_text(encoding="utf-8") if f and f.is_file() else ""
    parts = re.split(r"(?m)^##[ \t]+(.+?)[ \t]*$", text)
    entries, versions = [], []
    for k in range(1, len(parts) - 1, 2):
        head, body = parts[k].strip(), parts[k + 1].strip()
        version, _, when = (x.strip() for x in head.partition("·"))
        vid = prefix + "v" + re.sub(r"[^\w.]", "", version)
        pill = f"Version {html.escape(version)}" + (" · current" if not entries else "")
        entries.append(f'<article class="release-entry" id="{vid}"><span class="pill">{pill}</span>'
                       f'<h2>{html.escape(title)} {html.escape(version)}</h2>'
                       + (f'<p class="when">{html.escape(when)}</p>' if when else "")
                       + markdown.markdown(body, extensions=["extra", "sane_lists"]) + "</article>")
        short = when
        try:
            short = dt.datetime.strptime(when, "%d %B %Y").strftime("%d %b %Y").lstrip("0")
        except ValueError:
            pass
        versions.append(f'<li><a href="#{vid}">{html.escape(version)}</a><span>{html.escape(short)}</span></li>')
    return entries, versions


def changelog_blocks() -> tuple[str, str]:
    """The release notes of the program and of the MATLAB add-on, each from its own
    repository's docs/CHANGELOG.md, so the notes are written once and the site follows them
    at every build: the entries (one group each) and the versions beside them."""
    groups = [("RamanSuite", APP, "", "The program", "Windows, macOS and Linux"),
              ("MATLAB add-on", ADDON, "matlab-", "The MATLAB add-on", "RamanSuite inside MATLAB")]
    entries, versions = [], []
    for title, folder, prefix, label, sub in groups:
        e, v = _release_notes(folder, title, prefix)
        gid = prefix + "notes" if prefix else "program-notes"
        entries.append(f'<section class="release-group" id="{gid}"><h2 class="release-group-h">{label}'
                       f'<span>{sub}</span></h2>'
                       + ("\n".join(e) if e else '<p class="muted">No release yet.</p>') + "</section>")
        if v:
            versions.append(f'<li class="version-group">{label}</li>' + "".join(v))
    return "\n".join(entries), "".join(versions)


# =============================================================================================
# The home page's show piece: real windows of the program, in its light theme, stacked in
# perspective. Behind: 6 Figures and 1 Data (the measured series, coloured by temperature);
# in front: 3 Fit; and a card cropped from 5 Physics (the Klemens fit of a peak's shift).
# =============================================================================================
def _window(cls: str, shot: str, title: str, root: str, href: str, label: str, crop=None) -> str:
    """One window, a link to its feature: the title bar and a screenshot, or a crop of one
    (x, y, w, h in pixels of the 1360 x 852 screenshot)."""
    bar = (f'<span class="aw-bar"><img src="{root}assets/icon-32.png" width="16" height="16" alt="">'
           f'<span>{title}</span><i><b></b></i></span>')
    src = f'{root}assets/screens/{shot}?v={fingerprint("assets/screens/" + shot)}'   # fetched again once it changes
    if crop:
        x, y, w, h = crop
        style = f"width:{1360 / w * 100:.2f}%;left:{-x / w * 100:.2f}%;top:{-y / h * 100:.2f}%"
        body = (f'<span class="aw-crop" style="aspect-ratio:{w}/{h}">'
                f'<img src="{src}" width="1360" height="852" alt="" style="{style}"></span>')
    else:
        body = f'<img src="{src}" width="1360" height="852" alt="">'
    return f'<a class="awin {cls}" href="{root}{href}" aria-label="{label}">{bar}{body}</a>'


def hero_art(root: str) -> str:
    """Pointing at a window pulls it up out of the stack, like a letter out of an envelope (style.css)."""
    return ('<div class="art">\n  <div class="art-stage">'
            + _window("b2", "6_figures.webp", "RamanSuite · Figures", root, "features/figures/",
                      "Publication figures: the Figures stage")
            + _window("b1", "1_data.webp", "RamanSuite · Data", root, "features/spectral-processing/",
                      "Spectral processing: a temperature series in the Data stage")
            + _window("main", "3_fit.webp", "RamanSuite · Fit", root, "features/peak-fitting/",
                      "Peak fitting: a spectrum fitted with two peaks in the Fit stage")
            + _window("crop", "5_physics.webp", "Physics · Klemens fit", root, "features/phonon-physics/",
                      "Phonon physics: the Klemens fit of a peak shift against temperature",
                      crop=(700, 152, 650, 650))
            + "</div>\n</div>")


def products_cards(root: str) -> str:
    """The author's other software, as cards (the More software page)."""
    out = []
    for p in PRODUCTS:
        name = html.escape(p["name"])
        badge = ('<span class="badge">You are here</span>' if p.get("this")
                 else '<span class="badge">Coming soon</span>' if p.get("soon") else "")
        text = html.escape(p["text"].replace(" -- ", ", "))
        tags = html.escape(" · ".join(p.get("tags", [])))
        link = p.get("link", "")
        link = root if p.get("this") else link
        inner = (f'<img src="{root}{p["icon"]}" alt="" width="56" height="56"><div><h3>{name}{badge}</h3>'
                 f'<p class="tag">{html.escape(p["tagline"])}</p><p>{text}</p><p class="hint">{tags}</p></div>')
        out.append(f'<a class="pcard" href="{link}">{inner}</a>' if link else f'<div class="pcard">{inner}</div>')
    return '<div class="pcards">' + "".join(out) + "</div>"


# On GitHub Pages the 404 page is served at whatever address was asked for, so its links are made
# relative to a <base>: the project's folder on *.github.io, else the domain's top.
BASE_404 = ('<script>(function(){var p=location.pathname.split("/"),b="/";'
            'if(/\\.github\\.io$/.test(location.hostname)&&p.length>2&&p[1])b="/"+p[1]+"/";'
            'if(/\\/license\\.html$/.test(location.pathname)){location.replace(b+"license/");return;}'
            'document.write(\'<base href="\'+b+\'">\');})();</script>')


def build_pages(posts: list[dict]) -> None:
    """pages/*.html: hand-written, each with its path in the comment at the top."""
    for f in sorted((SITE / "pages").glob("*.html")):
        meta, body = meta_of(f.read_text(encoding="utf-8"))
        path = meta.get("path", f.stem + "/")
        rel = path + "index.html" if path.endswith("/") else (path or "index.html")
        if path in ("", "/"):
            rel = "index.html"
        root = root_of(rel)
        for k, v in page_blocks(root, posts).items():
            body = body.replace("{{" + k + "}}", v)
        page = render(body, title=meta.get("title", "RamanSuite"), description=meta.get("description", ""),
                      nav=meta.get("nav", ""), rel=rel)
        if rel == "404.html":
            page = page.replace('<meta charset="utf-8">', '<meta charset="utf-8">' + BASE_404, 1)
        write(rel, page)


# ---------------------------------------------------------------------------------------------
def build_features() -> None:
    for i, f in enumerate(FEATURES):
        rel = f"features/{f['slug']}/index.html"
        root = root_of(rel)
        facts = "".join(f'<div><dt>{html.escape(k)}</dt><dd>{html.escape(v)}</dd></div>' for k, v in f["facts"])
        items = "".join(f'<li><b>{html.escape(a)}</b><span>{html.escape(b)}</span><code>{html.escape(c)}</code></li>'
                        for a, b, c in f["items"])
        titles = help_titles()
        docs = "".join(f'<li><a href="{root}docs/{d}.html">{icon("book", 18)}{html.escape(titles.get(d, d))}</a></li>'
                       for d in f["docs"])
        caveat = (f'<p class="callout">{icon("info", 20)}<span>{html.escape(f["caveat"])}</span></p>'
                  if f.get("caveat") else "")
        if f.get("soon"):
            caveat += (f'<p class="callout soon"><span class="pill">Coming soon</span>'
                       f'<span>{html.escape(f["soon"])}</span></p>')
        prev_, next_ = FEATURES[i - 1], FEATURES[(i + 1) % len(FEATURES)]
        body = head(f"Features / {html.escape(f['title'])}", html.escape(f["head"]), html.escape(f["lead"]),
                    crumbs(("Features", f"{root}features/"), (f["title"], "")))
        body += f"""<div class="wrap">
<div class="split">
  <figure class="panel shot-panel">
    <figcaption><b>{html.escape(f['stage'])}</b><span>Screenshot of RamanSuite {VERSION}</span></figcaption>
    <img src="{root}assets/screens/{f['shot']}?v={fingerprint('assets/screens/' + f['shot'])}" width="1360" height="852" alt="{html.escape(f['alt'])}" loading="lazy">
  </figure>
  <aside class="panel facts">
    <h2>At a glance</h2>
    <dl>{facts}</dl>
    <a class="btn btn-pri" href="{root}docs/{f['docs'][0]}.html">{icon('book', 18)}Read the guide</a>
  </aside>
</div>
{caveat}
<section class="section">
  <h2>What it does</h2>
  <ul class="feature-list">{items}</ul>
  <p class="hint">The grey line under each is where it is in the program.</p>
</section>
<section class="section related">
  <h2>Read more</h2>
  <ul class="link-list">{docs}</ul>
</section>
<nav class="pager" aria-label="Other features">
  <a class="prev" href="{root}features/{prev_['slug']}/"><small>Previous</small>← {html.escape(prev_['title'])}</a>
  <a class="next" href="{root}features/{next_['slug']}/"><small>Next</small>{html.escape(next_['title'])} →</a>
</nav>
</div>"""
        write(rel, render(body, title=f"{f['title']} · RamanSuite", description=f["card"], nav="features", rel=rel))


# ---------------------------------------------------------------------------------------------
_HELP_TITLES: dict[str, str] = {}


def help_tree() -> list[dict]:
    """contents.json as groups: [{"title", "pages": [{title, page, keywords}]}]."""
    groups, loose = [], []
    for item in json.loads((HELP_SRC / "contents.json").read_text(encoding="utf-8")):
        if "children" in item:
            groups.append({"title": item["title"], "pages": item["children"]})
        else:
            loose.append(item)
    if loose:
        groups.append({"title": "Reference", "pages": loose})
    return groups


def clean_title(t: str) -> str:
    return re.sub(r"^(\d)\s+", r"\1 ", t)


def help_titles() -> dict[str, str]:
    if not _HELP_TITLES:
        for g in help_tree():
            for p in g["pages"]:
                _HELP_TITLES[p["page"].removesuffix(".html")] = clean_title(p["title"])
    return _HELP_TITLES


def help_page_html(name: str) -> str:
    over = SITE / "help-overrides" / f"{name}.html"
    t = (over if over.is_file() else HELP_SRC / "pages" / f"{name}.html").read_text(encoding="utf-8")
    t = t.replace("{{version}}", VERSION)
    # the app's page links -> the website's pages
    t = re.sub(r'<a data-page="([\w-]+)(#[\w-]+)?"', lambda m: f'<a href="{m.group(1)}.html{m.group(2) or ""}"', t)
    return t


def slug(text: str) -> str:
    s = re.sub(r"<[^>]+>|&[#\w]+;", "", text).lower()
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-") or "section"


def with_anchors(body: str) -> tuple[str, list[tuple[str, str]], str]:
    """The page with an id on every h2, its h2s for the 'On this page' list, and its h1 taken out."""
    toc, seen = [], set()
    h1 = ""
    m = re.search(r"<h1[^>]*>(.*?)</h1>", body, re.S)
    if m:
        h1 = m.group(1).strip()
        body = body[:m.start()] + body[m.end():]

    def add_id(m):
        inner = m.group(2)
        sid = slug(inner)
        while sid in seen:
            sid += "-2"
        seen.add(sid)
        toc.append((sid, re.sub(r"<[^>]+>", "", inner)))
        return f'<h2 id="{sid}"{m.group(1)}>{inner}</h2>'

    body = re.sub(r"<h2([^>]*)>(.*?)</h2>", add_id, body, flags=re.S)
    return body, toc, h1


def docs_sidebar(groups, current: str) -> str:
    out = ['<details class="doc-side" open><summary>Contents</summary>',
           '<label class="find small"><span class="sr">Search the documentation</span>'
           f'{icon("search", 18)}<input type="search" placeholder="Search the docs" data-find="" data-index="search.json"></label>',
           '<nav class="doc-nav" aria-label="Documentation">']
    for g in groups:
        out.append(f'<h2>{html.escape(g["title"])}</h2><ul>')
        for p in g["pages"]:
            name = p["page"].removesuffix(".html")
            kw = " ".join([p["title"], *p.get("keywords", [])]).lower()
            cur = ' aria-current="page"' if name == current else ""
            out.append(f'<li data-k="{html.escape(kw)}"><a href="{name}.html"{cur}>'
                       f'{html.escape(clean_title(p["title"]))}</a></li>')
        out.append("</ul>")
    out.append('<p class="none" hidden>No page matches. <a href="../help/">Ask for help</a>.</p></nav></details>')
    return "\n".join(out)


def build_docs() -> None:
    groups = help_tree()
    out = SITE / "docs"
    for sub in ("images", "icons"):
        if (HELP_SRC / sub).is_dir():
            shutil.copytree(HELP_SRC / sub, out / sub, dirs_exist_ok=True)
    flat = [(g, p) for g in groups for p in g["pages"]]
    for i, (g, p) in enumerate(flat):
        name = p["page"].removesuffix(".html")
        title = clean_title(p["title"])
        body, toc, h1 = with_anchors(help_page_html(name))
        prev_ = flat[i - 1][1] if i > 0 else None
        next_ = flat[i + 1][1] if i + 1 < len(flat) else None
        pager = '<nav class="pager" aria-label="Previous and next">'
        if prev_:
            pager += (f'<a class="prev" href="{prev_["page"]}"><small>Previous</small>'
                      f'← {html.escape(clean_title(prev_["title"]))}</a>')
        if next_:
            pager += (f'<a class="next" href="{next_["page"]}"><small>Next</small>'
                      f'{html.escape(clean_title(next_["title"]))} →</a>')
        pager += "</nav>"
        on_page = ""
        if len(toc) >= 2:
            on_page = ('<aside class="on-page" aria-label="On this page"><p class="side-label">On this page</p><ul>'
                       + "".join(f'<li><a href="#{a}">{html.escape(t)}</a></li>' for a, t in toc)
                       + f'</ul><p class="ver">For RamanSuite {VERSION}</p></aside>')
        content = (f'<div class="wrap doc-layout{" has-toc" if on_page else ""}">{docs_sidebar(groups, name)}'
                   f'<article class="doc">'
                   + crumbs(("Docs", "index.html"), (g["title"], ""), (title, ""))
                   + f'<h1>{h1 or html.escape(title)}</h1><div class="prose">{body}</div>{pager}</article>'
                   f'{on_page}</div>')
        write(f"docs/{name}.html", render(content, title=f"{title} · RamanSuite docs",
                                          description=f"RamanSuite documentation: {title}.", nav="docs",
                                          rel=f"docs/{name}.html"))
    # the landing page: the search, six ways in, and every page grouped
    ways = "".join([
        card("start.html", "download", "Getting started", "Requirements, installation and the first start.",
             "Start here"),
        card("tour.html", "layers", "Workflow guide", "The seven stages, from a folder of spectra to the report.",
             "Browse the workflow"),
        card("shapes.html", "fit", "Model reference", "Line shapes, backgrounds, their parameters and units.",
             "View the models"),
        card("variables.html", "file", "Files and variables", "What it reads, and how each spectrum's "
             "temperature is found.", "View formats"),
        card("projects.html", "shield", "Reproducibility", "Projects, the record of every step, and what is "
             "saved where.", "Read about projects"),
        card("troubleshooting.html", "help", "Troubleshooting", "Fitting, speed and export problems, and "
             "what to do.", "Find answers")])
    index = []
    for g in groups:
        items = "".join(
            f'<li data-k="{html.escape(" ".join([p["title"], *p.get("keywords", [])]).lower())}">'
            f'<a href="{p["page"]}">{html.escape(clean_title(p["title"]))}</a>'
            f'<span>{html.escape(", ".join(p.get("keywords", [])[:5]))}</span></li>' for p in g["pages"])
        index.append(f'<section class="hgroup"><h2>{html.escape(g["title"])}</h2><ul>{items}</ul></section>')
    search = ('<label class="find big" id="find"><span class="sr">Search the documentation</span>'
              f'{icon("search", 22)}<input type="search" placeholder="Search the documentation: Bose, Voigt, '
              'export, temperature…" data-find="" data-index="search.json" data-autofocus=""><kbd>Ctrl K</kbd></label>')
    content = (head("Documentation", "Find the right answer", "Installation, the workflow, line shapes and "
                    "models, files and practical guidance: the same help that comes with the program.",
                    extra=search)
               + f'<div class="wrap"><div class="cards c3 ways">{ways}</div>'
               f'<h2 class="section-title">Every page</h2><div class="help-index">{"".join(index)}'
               f'<p class="none" hidden>No page matches. Try another word, or <a href="../help/">ask for help</a>.'
               f'</p></div><p class="quick">Prefer one document? Read the '
               f'<a href="../assets/RamanSuite_User_Guide.pdf">user guide (PDF)</a>.</p></div>')
    write("docs/index.html", render(content, title="Documentation · RamanSuite",
                                    description="RamanSuite documentation: every stage, line shapes, physics "
                                                "models, projects and troubleshooting.", nav="docs",
                                    rel="docs/index.html"))


def build_search_index() -> None:
    """docs/search.json, what the documentation's search box looks through: every page split at
    its headings, one entry per section (page title, section heading, its text), so a result can
    open the page at the right place. Read by site.js only when someone types."""
    entries = []
    # each page's own keywords (contents.json): a word there ranks the page first
    keys = {p["page"]: " ".join(p.get("keywords", [])).lower() for g in help_tree() for p in g["pages"]}
    for f in sorted((SITE / "docs").glob("*.html")):
        if f.name == "index.html":
            continue
        page = f.read_text(encoding="utf-8")
        m = re.search(r'<article class="doc">(.*?)</article>', page, re.S)
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", page, re.S)
        if not m:
            continue
        art = re.sub(r'<nav class="(?:crumbs|pager)".*?</nav>', " ", m.group(1), flags=re.S)
        art = re.sub(r"<h1[^>]*>.*?</h1>", " ", art, flags=re.S)
        title = _plain(h1.group(1)) if h1 else f.stem
        # split at the headings that have an anchor: the text before the first one is the page's start
        parts = re.split(r'<h[23][^>]*\bid="([^"]+)"[^>]*>(.*?)</h[23]>', art, flags=re.S)
        sections = [("", "", parts[0])] + [(parts[k], _plain(parts[k + 1]), parts[k + 2])
                                          for k in range(1, len(parts) - 2, 3)]
        for anchor, heading, body in sections:
            text = _plain(body)
            if text or heading:
                entries.append({"u": f.name + (f"#{anchor}" if anchor else ""), "t": title, "s": heading,
                                "k": keys.get(f.name, ""), "x": text})
    (SITE / "docs" / "search.json").write_bytes(
        json.dumps(entries, ensure_ascii=False, separators=(",", ":")).encode("utf-8"))
    print(f"   docs/search.json: {len(entries)} sections")


def _plain(fragment: str) -> str:
    """Text of an HTML fragment: no tags, entities read, spaces collapsed."""
    t = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", fragment, flags=re.S)
    t = html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", t).strip()


# ---------------------------------------------------------------------------------------------
def build_tutorials() -> None:
    rel = "tutorials/index.html"
    levels = {"beginner": "Beginner", "intermediate": "Intermediate", "advanced": "Advanced"}
    cards = "".join(
        f'<a class="card" data-level="{lvl}" href="../docs/{page}.html"><span class="card-top">{icon(ic, 30)}'
        f'<span class="card-title">{html.escape(t)}</span></span><span class="card-text">{html.escape(text)}</span>'
        f'<span class="card-act">{levels[lvl]} · {html.escape(where)}{icon("chevron", 18)}</span></a>'
        for page, ic, t, text, lvl, where in TUTORIALS)
    chips = ('<div class="chips" role="group" aria-label="Show tutorials by level">'
             '<button type="button" class="chip" data-filter="all" aria-pressed="true">All tutorials</button>'
             + "".join(f'<button type="button" class="chip" data-filter="{k}" aria-pressed="false">{v}</button>'
                       for k, v in levels.items()) + "</div>")
    content = (head("Learn by doing", "From first spectrum to analysis", "Guided walkthroughs of the common "
                    "tasks, each a page of the documentation written step by step.", extra=chips)
               + f'<div class="wrap"><div class="cards c3" data-filtered="">{cards}</div>'
               f'<p class="none" hidden>No tutorial at this level yet.</p>'
               f'<p class="hint">New to RamanSuite? Begin with <a href="../docs/tour.html">Your first analysis</a>.</p></div>')
    write(rel, render(content, title="Tutorials · RamanSuite", description="Step-by-step guides to RamanSuite: "
                      "the first analysis, corrections, fitting, peak tracking, physics, figures and the report.",
                      nav="tutorials", rel=rel))


def _value(v: str) -> str:
    """A row's value: an address is a link (a DOI, a repository), the rest plain text."""
    if v.startswith("https://"):
        return f'<a href="{html.escape(v)}">{html.escape(v.removeprefix("https://"))}</a>'
    return html.escape(v)


def build_examples() -> None:
    rel = "examples/index.html"
    kinds = {"synthetic": "Synthetic", "experimental": "Experimental"}
    cards = "".join(
        f'<article class="card static" data-level="{e["kind"]}"><span class="card-top">{icon(e["icon"], 30)}'
        f'<span class="card-title">{html.escape(e["title"])}</span></span>'
        f'<span class="card-text">{html.escape(e["text"])}</span><dl class="mini">'
        + "".join(f'<div><dt>{html.escape(k)}</dt><dd>{_value(v)}</dd></div>' for k, v in e["rows"])
        + "</dl>"
        + (f'<a class="card-act plain" href="{e["href"]}">{html.escape(e["status"])} {icon("external", 16)}</a>'
           if e.get("href") else f'<span class="card-act plain">{html.escape(e["status"])}</span>')
        + "</article>" for e in EXAMPLES)
    chips = ('<div class="chips" role="group" aria-label="Show examples by kind">'
             '<button type="button" class="chip" data-filter="all" aria-pressed="true">All examples</button>'
             + "".join(f'<button type="button" class="chip" data-filter="{k}" aria-pressed="false">{v}</button>'
                       for k, v in kinds.items()) + "</div>")
    content = (head("Reproducible examples", "A library of worked spectra", "Example series with their settings "
                    "and the results to expect, for checking the analysis independently.", extra=chips)
               + f'<div class="wrap"><div class="cards c2" data-filtered="">{cards}</div>'
               f'<p class="none" hidden>No example of this kind yet.</p>'
               f'<p class="callout">{icon("info", 20)}<span>Synthetic series are generated with known constants, '
               f'so what the fit recovers can be compared with what was planted. Measured data are published '
               f'only with permission.</span></p></div>')
    write(rel, render(content, title="Examples · RamanSuite", description="Worked RamanSuite examples: a "
                      "synthetic temperature series and a measured TbFeO3 series.", nav="examples", rel=rel))


# ---------------------------------------------------------------------------------------------
def build_blog(posts: list[dict]) -> None:
    for p in posts:
        rel = f"blog/{p['slug']}.html"
        byline = p["date"].strftime("%d %B %Y").lstrip("0") + (f" · {html.escape(p['author'])}" if p["author"] else "")
        content = (f'<div class="wrap narrow post">'
                   + crumbs(("Blog", "index.html"), (p["title"], ""))
                   + f'<h1>{html.escape(p["title"])}</h1><p class="byline">{byline}</p>'
                   f'<div class="prose">{p["html"]}</div>'
                   f'<p class="back"><a href="index.html">{icon("arrow", 18)}All posts</a></p></div>')
        write(rel, render(content, title=f"{p['title']} · RamanSuite blog", description=p["summary"],
                          nav="blog", rel=rel))
    items = "".join(
        f'<li><time datetime="{p["date"]}">{p["date"].strftime("%d %b %Y").lstrip("0")}</time>'
        f'<a href="{p["slug"]}.html"><h2>{html.escape(p["title"])}</h2><p>{html.escape(p["summary"])}</p></a></li>'
        for p in posts) or '<li class="empty">No posts yet.</li>'
    content = (head("Project news", "Blog", "News about RamanSuite, notes on Raman analysis, and how the program "
                    "is made.") + f'<div class="wrap narrow"><ul class="posts">{items}</ul></div>')
    write("blog/index.html", render(content, title="Blog · RamanSuite",
                                    description="News and notes from the RamanSuite project.", nav="blog",
                                    rel="blog/index.html"))


def build_license() -> None:
    lic = (APP / "LICENSE").read_text(encoding="utf-8")
    rel = "license/index.html"
    content = (head("The project", "MIT License", "RamanSuite is free and open-source software: use, copy, modify "
                    "and share it, as long as the copyright and licence notice stay with it.")
               + f'<div class="wrap narrow"><div class="panel"><pre class="license">{html.escape(lic)}</pre></div>'
               f'<p class="hint">Example data published with the project may carry terms of its own, stated beside it. '
               f'Questions about the license: <a href="../contact/">get in touch</a>.'
               f'</p></div>')
    write(rel, render(content, title="License · RamanSuite", description="RamanSuite is released under the MIT License. "
                      "The full text and the third-party components.", nav="", rel=rel))


# ---------------------------------------------------------------------------------------------
def build_lattice() -> None:
    """A pale corner-sharing lattice of octahedra: decoration only, not a structure of any material."""
    r, out = 30.0, []
    for row in range(4):
        for col in range(4):
            cx = 40 + col * 2 * r + (r if row % 2 else 0)
            cy = 40 + row * 1.75 * r
            top, bot = (cx, cy - r), (cx, cy + r)
            left, right = (cx - r, cy), (cx + r, cy)
            front, back = (cx - 0.32 * r, cy + 0.26 * r), (cx + 0.32 * r, cy - 0.26 * r)

            def P(*pts):
                return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)
            out.append(f'<polygon class="f1" points="{P(top, left, front)}"/><polygon class="f2" points="{P(top, front, right)}"/>'
                       f'<polygon class="f2" points="{P(bot, left, front)}"/><polygon class="f1" points="{P(bot, front, right)}"/>')
            out.append(f'<path class="e" d="M{P(top)} L{P(left)} L{P(bot)} L{P(right)} Z M{P(top)} L{P(front)} '
                       f'L{P(bot)} M{P(left)} L{P(front)} L{P(right)} M{P(top)} L{P(back)} L{P(bot)} '
                       f'M{P(left)} L{P(back)} L{P(right)}"/>')
            out.append("".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2"/>' for x, y in (top, bot, left, right, front)))
            out.append(f'<circle class="c" cx="{cx:.1f}" cy="{cy:.1f}" r="2.6"/>')
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 330 290" fill="none">'
           '<style>.f1{fill:#C9D6F6;opacity:.55}.f2{fill:#E3EAFB;opacity:.7}'
           '.e{stroke:#8EA2D8;stroke-width:1;opacity:.75;fill:none}circle{fill:#8EA2D8}.c{fill:#6D86CC}</style>'
           + "".join(out) + "</svg>")
    write("assets/lattice.svg", svg)


def build_redirects() -> None:
    """The earlier site's pages, forwarding to their new address."""
    moves = {"features.html": "features/", "download.html": "download/", "faq.html": "help/#faq",
             "contact.html": "contact/", "privacy.html": "privacy/", "software.html": "software/"}
    for name in help_titles():
        moves[f"help/{name}.html"] = f"docs/{name}.html"
    for old, new in moves.items():
        root = root_of(old)
        target = root + new
        write(old, f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Moved · RamanSuite</title>'
                   f'<meta name="robots" content="noindex"><meta http-equiv="refresh" content="0; url={target}">'
                   f'<link rel="canonical" href="{target}"></head><body><p>This page has moved to '
                   f'<a href="{target}">{target}</a>.</p></body></html>')
    # what the earlier site kept that nothing uses now; old /license.html is sent on by the 404
    # page instead (a root file named license.* shows on GitHub as a second license)
    for stale in ("pages.css", "help/images", "help/icons", "license.html"):
        p = SITE / stale
        if p.is_dir():
            shutil.rmtree(p)
        elif p.is_file():
            p.unlink()


if __name__ == "__main__":
    print("RamanSuite website ->", SITE, " from", APP)
    # the user guide as the program ships it
    shutil.copy2(APP_RES / "RamanSuite_User_Guide.pdf", SITE / "assets" / "RamanSuite_User_Guide.pdf")
    posts = blog_posts()
    build_lattice()
    build_pages(posts)
    build_features()
    build_docs()
    build_search_index()
    build_tutorials()
    build_examples()
    build_blog(posts)
    build_license()
    build_redirects()
    try:
        import i18n
        i18n.localize()
    except ImportError as e:
        print("   (the other languages need beautifulsoup4: uv run --with markdown --with beautifulsoup4 "
              f"python build.py; {e})")
    print("done")
