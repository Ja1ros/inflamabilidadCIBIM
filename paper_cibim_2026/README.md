# Manuscrito CIBIM 2026 en LaTeX

Este directorio contiene un borrador en LaTeX del informe técnico para el formato del Congreso Iberoamericano de Ingeniería Mecánica.

## Archivos

- `main.tex`: manuscrito principal en español.
- `figures/`: carpeta para figuras del artículo.

## Qué ya quedó listo

- estructura adaptada a la plantilla CIBIM observada en `document_word_ES_v3.docx`
- título del trabajo incorporado
- resumen, keywords, introducción, metodología, resultados, conclusiones, reconocimientos y referencias
- tablas académicas ya maquetadas en LaTeX
- un placeholder de figura para la gráfica final de cambio de régimen con PELT

## Qué debes revisar antes de enviar

- reemplazar autores, afiliaciones y correos
- confirmar si el rango temporal correcto termina en agosto de 2023 o septiembre de 2023
- sustituir la figura placeholder por la figura final del análisis por secciones
- completar el valor del árbol de decisión si quieres reportarlo en la tabla comparativa
- ajustar reconocimientos y referencias según la versión final aprobada

## Compilación sugerida

```powershell
pdflatex main.tex
pdflatex main.tex
```

En este entorno no había una distribución TeX instalada, por eso dejé el `.tex` listo pero no compilado aquí.
