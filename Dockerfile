FROM python:3.12

# Define build argument for model name with a default value
ARG MODEL_NAME="granite4:3b"

WORKDIR /usr/local/pftest

COPY ci/download_model.sh ./download_model.sh
RUN chmod +x ./download_model.sh

# COPY ci/run_app.sh ./run_app.sh
COPY run_app.sh ./run_app.sh
RUN chmod +x ./run_app.sh

COPY ./app ./app

# Install Python and dependencies
# RUN apt-get update && apt-get install -y python3 python3-pip
RUN python -m pip install --upgrade pip && \
    pip install --no-cache-dir -r ./app/requirements.txt

# Expose the Ollama API port
EXPOSE 11434

# Install Ollama CLI
RUN echo "Installing Ollama CLI..."
RUN curl -fsSL https://ollama.com/install.sh | sh

# Download the requested model in order to keep it in image
RUN echo "Download model: ${MODEL_NAME}"
RUN ./download_model.sh ${MODEL_NAME}

# COPY ci/run_model.sh ./run_model.sh
# RUN chmod +x ./run_model.sh
# ENV MODEL_NAME_ENV=$MODEL_NAME
# ENTRYPOINT ./run_model.sh ${MODEL_NAME_ENV}

ENTRYPOINT ["./run_app.sh"]