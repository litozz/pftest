#!/bin/bash
model_name=$1
echo "Starting Ollama server..."
ollama serve &  # Start Ollama in the background
sleep 5
echo "Ollama is ready, starting app..."
echo "Running model: ${model_name}"
ollama run $model_name