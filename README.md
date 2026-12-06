# LeadSales · Caída de uso como señal temprana de churn

Proyecto integrador del Equipo 6 Luxxos, TI3008C 601.

## Integrantes

- Galileo Jiménez Millán, A01707226
- Víctor Manuel Macías Nina, A01711663
- Gerardo Mireles Bautista, A01770165
- José Ernesto Solís Ramírez, A01706233

## Problema y alcance

LeadSales se entera de que una cuenta se va cuando ya se dio de baja. El tablero ayuda a Customer Success a decidir qué cuentas PyME revisar antes de que eso pase.

Empezamos buscando señales en el sentimiento de las conversaciones de soporte, pero esos datos solo llegan al 16 de agosto y no cubren toda la cartera. Por eso el análisis se centró en el uso de la plataforma y en la mora. De abril a septiembre de 2026, las cuentas que bajaron sus mensajes a la mitad de un mes a otro se dieron de baja en los 30 días siguientes en 19.04% de los casos, contra 4.55% del resto. Es una asociación, no prueba que la caída cause la baja.

El tablero usa el corte del 31 de octubre de 2026, el mismo de la presentación ejecutiva. Muestra la cola de cuentas por revisar según cinco reglas y la capacidad del equipo, el detalle de cada cuenta, la asignación de responsables, la exploración histórica, la evidencia, el desempeño del modelo y un registro de decisiones. Una persona autoriza cada acción.

## Tecnologías

Streamlit para la aplicación. El trabajo del supervisor es una secuencia de pantallas con filtros, formularios y registros, y Streamlit permite construirlas directamente en Python. Dash da más control sobre cada interacción, pero obliga a conectar a mano cada filtro con cada gráfica, algo que este flujo no necesita.

Plotly para las gráficas interactivas, pandas y NumPy para preparar los datos, scikit-learn y joblib para entrenar el modelo y guardarlo, y statsmodels para medir la asociación de la caída de uso con errores agrupados por cuenta, porque una misma cuenta aparece en varios meses.

## Enfoque de modelado

La unidad de análisis es una cuenta al cierre de cada mes y el horizonte es la baja en los 30 días siguientes.

El modelo es una regresión logística con mensajes, días activos, chats, leads, MRR, antigüedad, caída de mensajes, mora, plan y segmento. Se entrenó con los cortes de mayo a julio de 2026 y se probó con agosto y septiembre, para evaluarlo con meses que no vio. Obtuvo ROC-AUC de 0.726, PR-AUC de 0.159 contra 0.064 del azar y Brier de 0.0572 contra 0.0597 sin modelo. Se eligió porque su probabilidad se puede explicar variable por variable.

El modelo solo ordena el riesgo. Las alertas y el orden de la cola salen de las reglas: la caída de uso de 50% o más se revisa en máximo 15 días y se atiende primero por urgencia y MRR, dentro del cupo del equipo. El tablero carga el modelo guardado en models y no lo vuelve a entrenar.

## Limitaciones y supuestos

Los datos llegan al 31 de octubre de 2026, así que el resultado a 30 y 60 días de ese corte requiere datos de noviembre y diciembre.

No hay resultados de intervenciones; el efecto de atender a las cuentas se medirá en un piloto con grupo de comparación.

La capacidad del equipo, los costos de 2 horas y 55 dólares por atención y el catálogo de acciones son supuestos.

El MRR mide exposición, no pérdida evitable ni valor de vida del cliente.

La caída de mensajes casi no pesa dentro del modelo porque algunas cuentas multiplican su uso de un mes a otro; por eso la alerta se decide con la regla y no con la probabilidad.

Las decisiones y asignaciones se guardan en archivos locales de la carpeta app/registro.

## Instalación y ejecución

Se probó con Python 3.13. Desde la carpeta del proyecto:

    pip install -r requirements.txt
    streamlit run app/app.py

El tablero abre en http://localhost:8501.

Los datos de la carpeta data y el modelo de la carpeta models se generan con el notebook notebooks/01_datos_y_modelo.ipynb. Para volver a generarlos, coloca el paquete de LeadSales en data/raw/reto-tec-leadsales-datos-v3.zip y corre el notebook de principio a fin; la carpeta data/raw no se sube al repositorio.
