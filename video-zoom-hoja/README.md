# Zoom de una hoja al átomo (vídeo 9:16, 30 s, 100 % código)

Todo es procedural: sin fotos, vídeos, modelos descargados ni IA generativa. Imagen: Cycles (Blender como librería de Python) y un trazador volumétrico propio en C++. Sonido: síntesis con numpy.

| Toma | Archivo | Escala |
|---|---|---|
| 1 | `e1_hoja.py` | Hoja con rocío, cámara en mano (cm) |
| 2 | `e2_epidermis.py` | Epidermis, polen y estoma (décimas de mm) |
| 3 | `e3_mesofilo.py` | Células del mesófilo (decenas de µm) |
| 4 | `e4_celula.py` | Citoplasma: cloroplastos, núcleo, mitocondrias (µm) |
| 5 | `e5_cloroplasto.py` | Grana y tilacoides (cientos de nm) |
| 6 | `e6_membrana.py` | Bicapa lipídica, fotosistemas, ATP sintasa (nm) |
| 7 | `e7_clorofila.py` | Molécula de clorofila a (Å) |
| 8 | `e8_atomo.cpp` | Átomo de magnesio: nube electrónica y núcleo |

```bash
pip install bpy numpy scipy opencv-python-headless OpenEXR opencolorio   # Python 3.13, ffmpeg
python e1_hoja.py 0 146 2 720 14        # inicio fin paso ancho muestras (paso 2: el montaje interpola)
python e2_epidermis.py 0 110 2 648 10   # ídem: e3 96, e4 100, e5 92, e6 92, e7 88
g++ -O3 -march=native -ffast-math -fopenmp e8_atomo.cpp -o e8 && mkdir -p salida/e8 && ./e8 salida/e8 0 108 1 864 108
python sonido.py && python montaje.py   # -> salida/zoom_hoja_al_atomo.mp4
```

El núcleo atómico está muy ampliado respecto a la nube electrónica (a escala real sería invisible) y los colores a escala molecular son convencionales.
