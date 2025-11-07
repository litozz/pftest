#!/bin/bash
model_name=$1
echo "Starting Ollama server..."
echo "Trying to pull model: ${model_name}"
ollama serve &  # Start Ollama in the background
sleep 5
echo "Ollama is ready, creating the model..."
ollama pull ${model_name}