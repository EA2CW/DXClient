# EA2CW DXClient

Un cliente gráfico simple para conectarse a nodos de la red DX cluster (probado en nodos CC-Cluster y DXSpider) utilizando el protocolo telnet clásico o el nuevo protocolo ssh (solo con nodos DXSpider) 

El programa ha sido probado en Debian 12 y 13 con Xfce y Python3 ver 3.13

# Requisitos previos:

Antes de poder usarlo, debe instalar Python3. En Debian:
<pre>
    sudo apt udpate  
    sudo apt install python3
</pre>
Además hace falta instalar los módulos python: <b>python3-tk</b> y <b>python3-paramiko</b>

En Debian utilice el siguiente comando para instalarlos:
   <pre>sudo apt install python3-tk python3-paramiko</pre>

# Instalacion:

Copie los ficheros dxclient.py y default.conf.issue en cualquier directorio en el que tenga permiso de escritura. 

Por ejemplo: 
<pre>
    mkdir ~/dxclient 
    
    cd ~/dxclient
    
    cp dxclient.py .
    
    cp default.conf.issue .
</pre>

Asegurese de que el fichero dxclient.py tiene permiso para ejecutarse (siguiendo con el ejemplo):

    <pre>chmod u+x ~/dxclient/dxclient.py</pre>

Copie el fichero de configuración por defecto default.conf en el mismo directorio donde haya instalado el fichero dxclient.py.

Tras editarlo con sus parametros, protejalo de forma que solo el usuario pueda acceder a el con la orden:

  <pre>chmod 600 ~/dxclient/*.conf     # password is on plain text in the .conf files.</pre>

En el directorio existe un fichero de configuracion de ejemplo. Puede copiarlo y editarlo con:
<pre>
      cp ~/dxclient/default.conf.issue ~/dxclient/default.conf
    
      nano ~/dxclient/default.conf
</pre>

# Uso del programa: 

Ejecute el programa desde el directorio donde lo haya instalado de cualquiera de las siguientes formas:
<pre>
      ./dxclient.py                                 # usa default.conf by default
  
      ./dxclient.py ea2cw-4.conf                    # any .conf file. Read default.conf.issue for example
  
      ./dxclient.py my.conf host puerto usuario   # los parámetros mandan sobre el fichero
</pre>

# Notas

<b>Antes de usarlo:</b>

Hacer ejecutable el fichero .py con: <b>chmod u+x dxclient.py</b> y <b>./dxclient.py</b> o ejecutar como <b>python3 ./dxclient.py</b> si no quiere hacerlo ejecutable.

El fichero de configuracion por defecto es "default.conf"

Puedes usar el fichero "default.conf.issue" como referencia y crear un nuevo default.conf. Despues puedes crear distintos ficheros .conf con un editor de textos o usando la opcion "Settings" de la aplicacion.

El fichero de configuracion se puede incliur como primero parámetro y debe terminar en .conf

Los ficheros "*.conf" están en el mismo directorio que el fichero ejecutable "dxclient.py"

<b>Primer arranque</b>: Conviene hacerlo desde una ventana del S.O. para ver si existen errores. 

<b>Login usando telnet</b>: envía el usuario cuando el nodo lo pide (login:). Si pide contraseña (password:), usa la del fichero o la pregunta en una ventana emergente.

<b>Eco local</b>: si en conexiones telnet se ven las órdenes repetidas, poner el parametro "eco_local = no" en el fichero .conf
