model_to_use=$1
docker build --build-arg MODEL_NAME=$model_to_use -t pftest-app .
docker run -it pftest-app:latest