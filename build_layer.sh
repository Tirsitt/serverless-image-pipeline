#!/bin/bash
# Run in AWS CloudShell (region eu-north-1)
mkdir -p layer/python && cd layer
pip install pillow --platform manylinux2014_x86_64 --python-version 3.12 --only-binary=:all: --target python
zip -r pillow-layer.zip python
aws lambda publish-layer-version \
  --layer-name pillow-py312 \
  --zip-file fileb://pillow-layer.zip \
  --compatible-runtimes python3.12 \
  --compatible-architectures x86_64 \
  --region eu-north-1
