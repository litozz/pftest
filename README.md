# Prueba técnica - Carlos Martínez

## Explicación de la solución
### Enfoque de la prueba
Dados los requisitos de la prueba se decide implementar un agente. Este agente gestionará distintos estados representados en un grafo.
Este agente seguirá el ciclo TAO (Thought-Action-Observation).

![](static/graph.png)

1. En primer lugar entra en estado `greet`, de forma que imprime un mensaje de saludo. A contuniación entra en estado `get_user_message`. El humano ingresa un mensaje y a continuación pasa al estado `llm`. En el estado `get_user_message`, el usuario podrá salir del agente escribiendo `/bye`, por lo que llegaría al nodo `END`.
2. Cuando el agente entra en estado `llm`, entra en la fase Tought del ciclo TAO. Aquí el modelo del lenguaje evaluará el mensaje del usuario y decidirá si necesita usar una herramienta (tool) o su propia base de conocimiento para resolver la petición del usuario. 
   1. Si el agente necesita usar una tool, la llamará entrando en estao `tool`, lo que implica que el agente entra en la fase Action del ciclo TAO. Posteriormente, vuelve al estado `llm` para evaluar el mensaje devuelto por la tool. Esta sería la fase Observation del ciclo TAO.
   2. Si, por el contrario, no se necesita o no existe una tool para resolver la petición del cliente, el propio LLM construirá su respuesta y volverá al estado reroute.
3. El estado reroute redirigirá la conversación al usuario de manera que se reconduzca la misma cuando esta diverge.

### Decisiones técnicas

Una vez decidido que se usa un agente y diseñado el grafo, usaremos las bibliotecas `langgraph` y `langchain` para implementarlo.

De cara a nutrir el agente con un modelo de lenguaje (LLM) se ha optado por la biblioteca `ollama`. Esta biblioteca disponibiliza un conjunto de LLMs open source que pueden descargarse en local y ejecutarse.

Uno de los requisitos de la prueba es que el agente pueda devolver un conjunto de elementos en base a una query lanzada en lenguaje natural. Para ello se desarrolla una tool que implementa una búsqueda semántica. Esta búsqueda semántica hará uso del modelo de embeddings `all-MiniLM-L6-v2` que se puede instanciar a través de la biblioteca `sentence-transformers`. El modo de proceder es, se calculan todos los embeddings del catálogo (nombre + descripción) en tiempo de construcción del agente. Cuando se ejecuta la tool, se calcula el embedding de la query y se calcula el dot product con los demás embeddings para rankear los productos más relevantes.
La elección del dot product como función de distancia en lugar de coseno, euclídea o manhattan se debe, primero, a la eficiencia computacional y que el dot product además de la cercanía entre vectores tiene en cuenta su magnitud.

Otro requisito es que los resultados se puedan ordenar por diferentes criterios. Para ello se desarrolla otra tool que toma los resultados devueltos y los ordena en base al criterio definido por el usuario (precio, marca, etc.)

Dado que la unica información semántica de los productos es su nombre y descripción, las tareas de comparación y recomendación se pueden delegar en el propio LLM, por lo que no es necesario desarrollar tools específicas para estos cometidos.

La gestión de dependencias y entornos virtuales se ha llevado a cabo con `uv` para agilizar el proceso de desarrollo.

### Productivización

Aunque se trata de una prueba técnica, se han implementado mecanismos para poner de manifiesto mi capacidad de automatizar la puesta en producción del producto. Para ello, se ha construido un Dockerfile con el fin de encapsular el entorno a nivel de bibliotecas de sistema operativo y dependencias python en una imagen Docker. Además se han implementado mecanismos automatizados para construir dicha imagen.

Se proporciona un script de construcción que se puede invocar mediante:

```
sh ./ci/build_and_run.sh <modelo>
```
Se ha optado por pasar como parámetro el nombre del modelo para agilizar la prueba de distintos modelos para la prueba. Los mejores resultados se han obtenido con el modelo `granite4:3b`, por lo que se recomienda ejecutar el comando:

```
sh ./ci/build_and_run.sh granite4:3b
```

## Prueba de funcionamiento
![](static/proof_of_working.png)

## Cosas que se han probado, quedan por probar o se podrían mejorar

* Se han probado múltiples modelos tales como `llama3.2`,`mistral`,`deepseek-coder-v2`,`llama3.3`,`granite3.1`,`deepseek-r1`,`phi3.5`,`gpt-oss`,`phi4-mini`,`phi4`,`qwen3` y `granite4`. Los mejores resultados se han obtenido con este último. Sin embargo, las principales limitaciones observadas por los modelos son tamaño excesivo (no se pueden ejecutar en local por memoria), no soporte para tools o exceso de alucinaciones. Aunque los mejores resultados se obtienen con `granite4`, se observan evidentes limitaciones cognitivas.
* Por comodidad se ha implementado un comando `/bye` que facilita mucho la sintaxis para salir. Sin embargo, sería más elegante implementar mecanismos que permitan al usuario salir con lenguaje natural. Por ejemplo, pidiendo al LLM que analice la conversación para determinar si el usuario tiene la intención de salir.
* Existe una excepción desconocida cuando se alcanza el nodo END porque no se puede serializar en JSON los elementos del estado (Dataframe). Se ha optado por capturar la excepción e ignorarla.
* La prueba pide que se pueda ejecutar en diferentes idiomas y, aunque el LLM tiene la capacidad de atender requests multilenguaje, los prompts de salida se escriben siempre en inglés. Habría que implementar un mecanismo de detección del lenguaje del usuario y traducir dichos prompts para ofrecerlos al usuario.
* Para no depender de suscripciones de pago ni compartir API KEYS, se ha optado por usar Ollama como plataforma intermediaria de modelos. Esto requiere usar el modelo en local y descargarlo, lo cual introduce tiempo de ejecución que no ocurriría llamando a una API.
* La aplicación está dockerizada por lo que no se requiere instalar dependencias en el equipo, sino que el Dockerfile las gestiona. Sin embargo, docker tiene una fuerte dependencia del hardware en el que se ejecuta, por lo que la ejecución de la prueba técnica podría ser muy lenta dependiendo de la máquina en la que se ejecute.
* Debido a falta de tiempo o desconocimiento no se han implementado funcionalidades específicas extra de observabilidad, o prompt management.







