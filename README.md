# DXClient

A simple graphic client for connecting dx cluster nodes (tested on cc-cluster and dxspider) using the classic telnet (any node) or new ssh protocol (only DXspider)

<em>Developed with love mainly by IA (Juanita) and carefully tuned by Mikel EA2CW</em>

* Fully written in python
  
* It has been already tested on Debian 12 & 13 with xfce. 

[Castellano - Spanish](../LEEME.md)

# Previous requisites

#Before using, python3 must be installed on the PC. Also you must install the following python3 modules:

python3-tk & python3-paramiko 

In Debian:

sudo apt install python3-tk python3-paramiko

Then limit access to the config files with:
chmod 600 *.conf     # password is on plain text in the .conf files.

# Uso: 
./dxclient.py                                 # usa default.conf by default
./dxclient.py ea2cw-4.conf                    # any .conf file. Read default.conf.issue for example
./dxclient.py my.conf host puerto usuario   # los parámetros mandan sobre el fichero

# Notas

Antes de usarlo: 
Hacer "chmod u+x dxclient.py" y "./dxclient.py" o ejecutar como "python3 ./dxclient.py"
El fichero de configuracion por defecto es "default.conf"
Puedes usar el fichero "default.conf.issue" como referencia y crear un nuevo default.conf. Despues puedes crear distintos ficheros .conf con un editor de textos o con la opcion "Settings" de la aplicacion.
El fichero de configuracion se puede incliur como primero parámetro y debe terminar en .conf
Los ficheros "*.conf" están en el mismo directorio que el fichero ejecutable "dxclient.py"
Primer arranque: Conviene hacerlo desde una ventana del S.O. para ver si existen errores. 
Login usando telnet: envía el usuario cuando el nodo lo pide (login:). Si pide contraseña (password:), usa la del fichero o la pregunta en una ventana emergente.
Eco local: si en conexiones telnet se ven las órdenes repetidas, poner el parametro "eco_local = no" en el fichero .conf

