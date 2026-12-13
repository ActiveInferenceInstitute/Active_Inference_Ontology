# Rendering Preamble

Template and the local renderer extract the LaTeX block below. The Pandoc
defaults supply the standard math, table, figure, and link packages. The extra
stretch helps TeX wrap long paths and digests without overflowing the margin.

```latex
\usepackage{geometry}
\geometry{margin=0.68in}
\setlength{\emergencystretch}{3em}
\definecolor{OntologyRed}{HTML}{A31319}
\AtBeginDocument{\hypersetup{colorlinks=true,allcolors=OntologyRed,linkcolor=black}}
```
