# ZeitTrack — NFC Zeiterfassung & Control Horario (Nudge)

Aplicación portable para Windows de control horario y gestión de presencia mediante tecnología **NFC**, diseñada para simplificar el fichaje de los trabajadores y automatizar la generación de reportes y nóminas de horas.

---

## 🚀 Características Principales

1. **Fichaje Simple con Tarjeta/Llavero NFC:**
   - **Solo es obligatoria la presencia de Entrada y Salida.** Los empleados no necesitan fichar cada vez que van a comer o a tomar un descanso.
   - Compatible con cualquier lector NFC/RFID USB estándar en modo emulación de teclado (HID Keyboard Wedge), lectores PC/SC o simulación rápida desde la interfaz.
   - Si se escanea una tarjeta no registrada, la aplicación ofrece registrar al nuevo trabajador de inmediato.

2. **Reglas de Pausas y Descansos:**
   - **Pausa de Mediodía (Almuerzo/Comida):**
     - Por defecto es de **1 hora (60 minutos)**.
     - Este dato es totalmente **corregible y personalizable por trabajador** (en su ficha de empleado) y también modificable manualmente en el registro de cualquier día si hubo una variación.
   - **Pausa de las 9:00 (Descanso de la mañana):**
     - Es **fija de media hora (30 minutos)**.
     - Se puede **habilitar o deshabilitar** tanto en el perfil del trabajador como de forma individual en cada jornada diaria.
   - **Cómputo Neto Automatizado:**
     $$\text{Horas Netas} = (\text{Salida} - \text{Entrada}) - \text{Pausa Mediodía} - (30\text{ min si pausa 9:00 está activa})$$

3. **Generación de Reportes en PDF:**
   - **Reportes Manuales (Por Rango de Fechas):**
     - Permite definir libremente **de qué día hasta qué día** se desea analizar.
     - Filtros por trabajador y por empresa.
     - Vista previa en pantalla con tarjetas de métricas (Horas netas, horas brutas, total pausas, días trabajados).
     - Exportación a PDF corporativo con firma del trabajador y responsable.
   - **Reportes Semanales Automáticos (PDF por persona y por semana):**
     - Automatización semanal que procesa los datos y guarda un archivo PDF estructurado **por persona y por semana**.
     - Estructura de carpetas organizada:  
       `reportes_semanales/Semana_XX_YYYY/[Nombre_Trabajador]_Semana_XX.pdf`
     - Incluye desglose diario, pausas aplicadas, totales netos y casillas de validación.

4. **100% Portable para Windows:**
   - Base de datos SQLite local autónoma (`data/zeittrack.db`). No requiere instalar servidores ni configurar bases de datos externas.
   - Ejecutable compilado independiente que no requiere tener Python instalado.

---

## 📂 Estructura del Proyecto

```
Time tracking via NFC/
├── src/
│   ├── database.py          # Gestión de base de datos SQLite y modelos
│   ├── calculations.py      # Lógica de cálculo de horas y reglas de pausas
│   ├── pdf_generator.py     # Generador de reportes PDF oficiales con ReportLab
│   ├── styles.py            # Tema visual oscuro y estilos modernos
│   └── ui/
│       ├── main_window.py   # Ventana principal y menú lateral
│       ├── terminal_tab.py  # Terminal de lectura NFC y actividad en tiempo real
│       ├── log_tab.py       # Registro diario de fichajes y corrección manual
│       ├── employees_tab.py # Gestión de trabajadores y pausas por defecto
│       ├── reports_tab.py   # Reportes manuales y automáticos semanales
│       └── settings_tab.py  # Configuración, rutas y empresa
├── main.py                  # Punto de entrada de la aplicación
├── build_portable.py        # Script de compilación portable con PyInstaller
├── test_app.py              # Suite de pruebas automatizadas
├── run.bat                  # Lanzador rápido en Windows
└── requirements.txt         # Dependencias Python (PyQt6, ReportLab, PyInstaller)
```

---

## 🛠️ Instalación y Uso

### Opción 1: Ejecutar desde Código Fuente (Python)

1. Clonar el repositorio:
   ```bash
   git clone https://github.com/cast0rtech/Nudge.git
   cd Nudge
   ```

2. Instalar dependencias:
   ```bash
   pip install -r requirements.txt
   ```

3. Iniciar la aplicación:
   - Doble clic en `run.bat` o ejecutando:
     ```bash
     python main.py
     ```

### Opción 2: Compilar el Ejecutable Portable (.exe)

Para crear la versión portable lista para distribuir en memorias USB o carpetas compartidas:

```bash
python build_portable.py
```

El ejecutable quedará generado en la carpeta `dist/ZeitTrack-NFC/ZeitTrack-NFC.exe`.

---

## 📋 Verificación y Pruebas

Para validar el funcionamiento del motor de cálculo de pausas, base de datos y generación de PDFs:

```bash
python test_app.py
```

---

## 📄 Licencia

Desarrollado para control horario eficiente y transparente. Libre de uso según las necesidades del proyecto.
