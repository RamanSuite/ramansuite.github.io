---
title: RamanSuite 1.0.0: the same analysis, without MATLAB
date: 2026-11-28
author: Shubham Farswan
summary: RamanSuite has been written again in Python. The stages, the tools and the formulas are those of the MATLAB version; what changes is that it needs no MATLAB, and its window is much faster.
---

RamanSuite began inside MATLAB. That made it easy to build, but every click went through MATLAB's
window toolkit, and anyone who wanted to use it needed MATLAB.

**RamanSuite 1.0.0 is the same program, written again in Python.** It comes as one Windows installer with
everything inside, and it opens and redraws much faster.

## The same formulas

The numbers matter more than the window. Every calculation was ported line for line from the MATLAB
code, in the same order of operations, and checked against reference results written by the MATLAB version: the
corrections, the line shapes, the fitting, the peak tracking and the physics.

## The same program

The seven stages are where they were, with the same tools: Data, Correct, Fit, Peaks, Physics, Figures and
Report. A few things are new around them:

- every plot has tools to pan, zoom, restore the view, read off a point and export;
- the background model, the snapshots, the fit tree and the parameters can each have a window of their own;
- stages are built the first time they are opened, so the program starts sooner.

## Get it

RamanSuite 1.0.0 is on the [download page](../download/). The [documentation](../docs/) covers
every stage, and the [FAQ](../help/) answers the common questions.

RamanSuite is free and open-source software, released under the [MIT License](../license/).
