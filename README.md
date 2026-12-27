# Two Lungs: Smart Anatomy Test

G12 capstone, October 11th District STEM High School, Group 29336: Khalid Walid, Mahmoud Mohamed, Hamza Ahmed.

A tablet station that tests students on the chest. A camera AI checks where they place the organ pieces, and sensors follow their breathing and heart rate.

| Folder | What is inside |
| --- | --- |
| [`app`](app) | The tablet app: pages, voice, the trained camera AI, and the Google Sheets link |
| [`ai-training`](ai-training) | The code that trained the camera AI |
| [`hardware`](hardware) | The Raspberry Pi Pico W code and the heart sensor tests |
| [`documents`](documents) | Protocols, poster files and logbook |

## How the parts connect

1. The tablet camera sees the board, and the AI on the tablet checks each piece.
2. The Pico W sends the belt and heart readings to the tablet over Bluetooth.
3. The app scores the test, saves it on the tablet, and sends it to Google Sheets.

This branch is a tidy view of the project for reading. The live website runs from the `main` branch, which holds the same files in a different layout. Paths inside the older documents follow the `main` layout.
