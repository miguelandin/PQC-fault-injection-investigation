# Memoria final (LaTeX)

| Fichero | Contenido |
|---|---|
| `memoria.tex` | Fuente completa de la memoria (un solo fichero) |
| `figuras/` | Capturas de la fase 0 (figura 1) y mapa del barrido (figura 2) |
| `20261212_memoria-final.pdf` | PDF compilado el 12/12/2026 |

## Compilar

```
cd docs/paper
latexmk -pdf memoria.tex
```

Sin `latexmk`, ejecutar `pdflatex memoria.tex` dos veces (la segunda resuelve el índice, las
referencias cruzadas y la bibliografía). El resultado es `memoria.pdf`.

### Paquetes necesarios

Arch Linux:

```
sudo pacman -S --needed texlive-basic texlive-latex texlive-latexrecommended \
    texlive-latexextra texlive-fontsrecommended texlive-langspanish texlive-binextra
```

Debian/Ubuntu:

```
sudo apt install texlive-latex-extra texlive-fonts-recommended texlive-lang-spanish latexmk
```

También compila en Overleaf: subir `memoria.tex` y la carpeta `figuras/`, con el compilador
pdfLaTeX.

### Errores habituales

- `babel: Unknown option 'spanish'` → falta el paquete de idioma español (`texlive-langspanish`
  o `texlive-lang-spanish`).
- `File 'xltabular.sty' not found` (o `tocloft.sty`, `makecell.sty`) → falta `texlive-latexextra`.
- Índice o referencias con `??` → falta la segunda pasada de `pdflatex`.
