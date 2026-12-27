# model

The trained camera AI that runs on the tablet.

| File | What it is |
| --- | --- |
| `mobilenet-feat.onnx` | MobileNetV2: ready-trained network, turns a picture into 1,280 numbers |
| `zone-head.json` | The part we trained: turns those numbers into 10 categories |
| `zone-model.json` | Smaller backup AI, used if the main one cannot load |
