# DXClient

A simple graphic client for connecting dx cluster nodes (tested on cc-cluster and dxspider) using the classic telnet (any node) or new ssh protocol (only DXspider)

<em>Developed with love mainly by IA (Juanita) and carefully tuned by Mikel EA2CW</em>

* Fully written in python
  
* It has been already tested on Debian 12 & 13 with xfce. 

[Instrucciones en castellano - spanish](./LEEME.md)

# Previous requisites

#Before using, python3 must be installed on the PC. Also you must install the following python3 modules:

python3-tk python3-paramiko 

In Debian use:

<pre>sudo apt install python3-tk python3-paramiko</pre>

Then limit access to the config files with:
<pre>chmod 600 *.conf     # password is on plain text in the .conf files</pre>

# Uso: 

Se puede arrancar de varias formas:

<pre>
./dxclient.py                                 # usa default.conf by default

./dxclient.py ea2cw-4.conf                    # any .conf file. Read default.conf.issue for example

./dxclient.py my.conf host puerto usuario     # los parámetros mandan sobre el fichero
</pre>

# Notas

Antes de usarlo, hacer <pre>chmod u+x dxclient.py</pre> y <pre>./dxclient.py</pre> o ejecutarlo como <pre>python3 ./dxclient.py</pre>

El fichero de configuracion por defecto es <b>default.conf</b>

Puedes usar el fichero <b>default.conf.issue</b> como referencia y crear un nuevo <b>default.conf</b> a partir de el. Despues puedes crear distintos ficheros <b>filename1.conf</b>, <b>filename2.conf</b> con un editor de textos o con la opción "Settings" de la aplicacion, que permite guardar las distintas configuraciones en ficheros .conf.

El fichero de configuracion se puede incluir como primer parámetro en la línea de comandos y debe terminar en .conf

Los ficheros "*.conf" deben colocarse en el mismo directorio que el fichero ejecutable <b>dxclient.py</b>

<b>Primer arranque</b>: Conviene hacerlo desde una ventana del S.O. para ver si existen errores. 

<b>Login usando telnet</b>: envía el usuario cuando el nodo lo pide (login:). Si pide contraseña (password:), usa la del fichero o la pregunta en una ventana emergente.

<b>Eco local</b>: si en conexiones telnet se ven las órdenes repetidas, poner el parametro "eco_local = no" en el fichero .conf

