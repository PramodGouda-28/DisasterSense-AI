# DisasterSense AI
### Multimodal Disaster Assessment and Emergency Response Prioritization System

## 1. Project Overview

DisasterSense AI is a multimodal AI-based prototype designed to support preliminary disaster damage assessment and emergency response prioritization.

The system accepts disaster-related images and textual descriptions as input. It analyzes both modalities using machine learning and deep learning models, combines their predictions through probability-level fusion, and generates an assessment with a humanitarian category, emergency priority, and recommended action.

The project aims to support disaster assessment by combining visual and textual information in a single system.

**Important:** DisasterSense AI is an academic research prototype. Its predictions are intended for preliminary decision support and must not replace field verification, trained emergency responders, or official emergency management decisions.


## 2. Key Features

- **Image-Based Damage Classification:** Analyzes disaster images using the EfficientNetB0 deep learning model.
- **Text-Based Damage Classification:** Analyzes disaster-related text using TF-IDF and Logistic Regression.
- **Multimodal Fusion:** Combines image and text prediction probabilities using a weighted fusion approach.
- **Humanitarian Classification:** Identifies humanitarian information using a trained classification model.
- **Emergency Prioritization:** Generates an emergency priority based on the assessment.
- **Recommended Actions:** Provides response recommendations through a rule-based response engine.
- **Review Support:** Stores assessment review records using SQLite.
- **Optional GPU Assessment:** Supports an additional GPU-based image assessment service.


## 3. System Architecture

The DisasterSense AI workflow consists of the following stages:

1. **Input:** The user provides a disaster-related image and textual description.
2. **Image Analysis:** EfficientNetB0 predicts the damage category from the image.
3. **Text Analysis:** TF-IDF and Logistic Regression classify the damage level from the text.
4. **Multimodal Fusion:** The image and text prediction probabilities are combined using weights of 0.71 and 0.29, respectively.
5. **Humanitarian Classification:** A trained SVM classifier identifies the humanitarian category.
6. **Emergency Response:** The response engine generates an emergency priority and recommended action.
7. **Review Storage:** Assessment review records are stored in an SQLite database.



## 4. Models Used

| Component | Model / Technique |
|---|---|
| Image Damage Classification | EfficientNetB0 (Frozen) |
| Text Damage Classification | TF-IDF + Logistic Regression |
| Humanitarian Classification | Support Vector Machine (SVM) |
| Multimodal Fusion | Probability-Level Weighted Fusion |
| Emergency Response | Rule-Based Response Engine |

### Fusion Configuration

The system combines image and text prediction probabilities using the following weights:

- Image model weight: 0.71
- Text model weight: 0.29

## 5. Technology Stack

- **Programming Language:** Python
- **Backend:** Flask
- **Deep Learning:** TensorFlow, Keras
- **Machine Learning:** Scikit-learn
- **Data Processing:** NumPy, SciPy
- **Image Processing:** Pillow
- **Model Serialization:** Joblib
- **Database:** SQLite
- **Frontend:** HTML, CSS, JavaScript

## 6. Dataset

This project uses the CrisisMMD dataset for disaster-related image and text analysis.

The dataset is not included in this GitHub repository because of its size and dataset redistribution considerations.

Users must obtain the dataset separately through its official distribution source if they wish to reproduce the training and evaluation experiments.

## 7. Installation and Execution

### Prerequisites

- Python 3.12
- Git
- Required model files
- CrisisMMD dataset (for training and research experiments)

### Step 1: Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd AI_Disaster_Response
```

### Step 2: Create a Virtual Environment

```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Run the Flask Application

```bash
python flask_app/app.py
```

Open the local URL displayed in the terminal in your web browser.

## 8. Required Model Files

The following trained model artifacts are required for the main Flask application:

```text
models/
├── efficientnetb0_frozen_best.keras
├── disastersense_text_model.pkl
├── disastersense_tfidf_vectorizer.pkl
├── humanitarian_classifier_combined_svm.joblib
└── disastersense_fusion_config.json
```

These files must be placed in the `models/` directory before running the application.

**Important:** Only load trusted Joblib and Pickle model files because loading untrusted serialized files can execute malicious code.

## 9. Model Evaluation Results

The following results were obtained from the 71:29 fusion configuration.

| Model | Test Accuracy | Macro F1-Score |
|---|---:|---:|
| Image Model | 61.07% | 0.5137 |
| Text Model | 54.58% | 0.4708 |
| Multimodal Fusion | 61.26% | 0.5149 |

**Evaluation details:**
- Test records: 524
- Image model weight: 71%
- Text model weight: 29%

**Evaluation limitation:** These results are from a re-evaluation of a previously exposed test set. They should not be interpreted as independent external validation or evidence of real-world operational performance.

## 10. Optional GPU Integration

The project includes an optional GPU integration component.

- `integration/flask_bridge/gpu_client.py` connects the Flask application to the GPU worker.
- `integration/gpu_worker/server.py` contains the GPU worker service.

The GPU worker depends on additional source files and trained model weights maintained outside this repository. It is not a standalone service with the files included here.

The main Flask application can be used separately, subject to its required model artifacts and dependencies.

## 11. Limitations

- The system depends on the quality and representativeness of the input image and text.
- Distinguishing between mild and severe damage remains challenging.
- The reported test results are based on a previously exposed test set.
- Independent external validation is still required.
- The system is an academic prototype and has not been established as a replacement for professional disaster assessment.
- Emergency recommendations require human verification.

## 12. Future Enhancements

- Improve damage classification, particularly mild and severe damage.
- Evaluate the system using independent disaster datasets.
- Improve multimodal fusion techniques.
- Enhance location-based disaster assessment.
- Strengthen GPU integration and deployment.
- Conduct real-world validation with appropriate domain experts.

## 13. Project Purpose

DisasterSense AI was developed as an MCA academic research project to explore how multimodal artificial intelligence can support preliminary disaster damage assessment and emergency response prioritization.
