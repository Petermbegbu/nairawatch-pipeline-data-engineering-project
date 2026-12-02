
# Use Apache Airflow 3.4.0 with Python 3.14 (base image)
FROM apache/airflow:3.4.0-python3.14

# Define versions for dependency constraints
ARG AIRFLOW_VERSION=3.4.0
ARG PYTHON_VERSION=3.14

USER airflow

WORKDIR /opt/airflow

# Copy project dependencies
COPY requirements.txt /requirements.txt

# Install dependencies using Airflow's official constraints
RUN pip install --no-cache-dir "apache-airflow==${AIRFLOW_VERSION}" -r /requirements.txt \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-${PYTHON_VERSION}.txt"

