# Proyecto Cajero Automatico - Banco
Francisco Lobaton
Luis Ordoñez
Frank Zerpa

**ULA-TC** Este proyecto es una simulación de un sistema de cajero automático conectado a un servidor bancario central. Está diseñado bajo una arquitectura cliente-servidor donde el banco gestiona la base de datos y la seguridad, mientras que el cajero valida las interacciones del usuario.

El sistema del cajero puede ser ejecutado en dos modalidades diferentes según tu preferencia:
1. Interfaz de línea de comandos (Terminal).
2. Interfaz gráfica de usuario interactiva (GUI).

## Requisitos Previos

- Python 3.x instalado en el sistema.
- Acceso a una terminal (macOS/Linux/Windows) o línea de comandos.

## Instalación y Configuración

Se recomienda utilizar un entorno virtual de Python para instalar las dependencias y evitar conflictos con tu sistema operativo.

1. (Opcional) Desde la raiz del proyecto. Si ya tienes un entorno virtual con errores o deseas empezar de cero, desactívalo y elimínalo:
Este proyecto sirve como puente entre la gestión de memoria (Proyecto 1) y el desarrollo de aplicaciones concurrentes en red (Proyecto 3).


```text
deactivate
rm -rf venv
```

2. Crea un nuevo entorno virtual en la carpeta principal del proyecto:

```text
python3 -m venv venv
```

3. Activa el entorno virtual:

```text
source venv/bin/activate
```

4. Instala todas las dependencias necesarias (FastAPI para el servidor, Flet para la interfaz gráfica y Requests para la conexión en red):

```text
pip install fastapi uvicorn pydantic requests flet
```

**Ejeucion del sistema**
Para que el proyecto funcione, debes levantar primero el servidor del banco y luego ejecutar el cajero automático.

Paso 1: Iniciar el Servidor del Banco
Abre una terminal en la raíz del proyecto, asegúrate de tener el entorno virtual activado e inicia el backend:

```text
source venv/bin/activate
cd banco
uvicorn banco:app --reload
```

Paso 2: Iniciar el Cajero Automático
Abre una nueva pestaña o ventana de terminal (manteniendo el servidor del banco corriendo en la anterior). En esta nueva terminal, activa el entorno virtual, entra a la carpeta del cajero y elige la versión que deseas ejecutar.

Ambas versiones requieren que pases como argumento el archivo de configuración del chip (cajero_01_chip.json), el cual contiene las credenciales de hardware del cajero.

```text
source venv/bin/activate
cd cajero
```

Opción A: Cajero en Terminal (CLI)
Para interactuar con el cajero directamente usando texto en la consola, ejecuta:

```text
python3 cajero.py cajero_01_chip.json
```

Opción B: Cajero con Interfaz Gráfica (GUI)
Para abrir la ventana nativa de escritorio que simula los botones y la pantalla de un cajero físico, ejecuta:

```text
python3 cajero_gui.py cajero_01_chip.json
```


Uso de la Aplicación
Una vez que el cajero inicia, validará la conexión y las credenciales MAC con el servidor del banco.

Selecciona una de las tarjetas de prueba indicadas en la pantalla inicial.

Utiliza el teclado numérico para ingresar el PIN de seguridad.

Puedes navegar por los menús utilizando los botones laterales (L1, L2, L3, L4) para consultar saldo o retirar efectivo.

Las transacciones descontarán los billetes de la memoria local del cajero y sincronizarán el saldo en el banco mediante un protocolo de base de datos de dos fases (Commit/Rollback).

## 📂 Estructura del Proyecto

```text
Proyecto/
├── bin/                # Binarios compilados
├── banco/            Implementacion de banco
│   ├── __pycache__  #python files
│   └── banco.py     #Automata de banco
|   └── atms_registry.json    # whitelist de cajeros del banco
├── cajero/                # Implementación de Cajero
│   ├── cajero.cpy          # Automata de Cajero
│   ├── cajero_01_chip.json  # chip identificador de un cajero
│   └── cajero_gui.py    # programa visual
├── venv/           # Variables de entorno
```


