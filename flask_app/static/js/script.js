/* =========================================================
   DisasterSense AI
   Frontend Assessment Controller
   Preserves existing Flask /predict integration
========================================================= */


/* =========================================================
   DOM ELEMENTS
========================================================= */

const assessmentForm = document.getElementById("assessmentForm");

const imageInput = document.getElementById("imageInput");
const uploadArea = document.getElementById("uploadArea");
const imagePreview = document.getElementById("imagePreview");

const descriptionInput = document.getElementById("description");
const locationInput = document.getElementById("location");

const analyzeButton = document.getElementById("analyzeButton");
const loadingMessage = document.getElementById("loadingMessage");
const errorMessage = document.getElementById("errorMessage");

const resultsSection = document.getElementById("resultsSection");

/* HUMAN REVIEW ELEMENTS AND STATE */
const reviewStatusElement = document.getElementById("reviewStatus");
const reviewMessageElement = document.getElementById("reviewMessage");
const confirmAssessmentButton = document.getElementById("confirmAssessmentButton");
const flagAssessmentButton = document.getElementById("flagAssessmentButton");

let currentAssessmentId = null;
let reviewRequestInProgress = false;

const MAX_FILE_SIZE = 10 * 1024 * 1024;

const ALLOWED_TYPES = [
    "image/jpeg",
    "image/png",
    "image/webp"
];

let previewObjectURL = null;


/* =========================================================
   IMAGE PREVIEW CLEANUP
========================================================= */

function clearImagePreview() {

    if (previewObjectURL !== null) {
        URL.revokeObjectURL(previewObjectURL);
        previewObjectURL = null;
    }

    imagePreview.replaceChildren();
}


/* =========================================================
   IMAGE PREVIEW
========================================================= */

function displayImagePreview(file) {

    clearImagePreview();

    previewObjectURL = URL.createObjectURL(file);

    const image = document.createElement("img");

    image.src = previewObjectURL;
    image.alt = "Selected disaster image";

    const meta = document.createElement("div");
    meta.className = "preview-meta";

    const name = document.createElement("p");
    name.textContent = file.name;

    const size = document.createElement("p");
    size.textContent =
        (file.size / 1024).toFixed(1) + " KB";

    const removeButton = document.createElement("button");

    removeButton.type = "button";
    removeButton.className = "remove-image";
    removeButton.textContent = "✕ Remove";

    removeButton.addEventListener("click", function () {

        imageInput.value = "";

        clearImagePreview();

        showError("Image removed. Please select a disaster image.");

    });

    meta.append(name, size, removeButton);

    imagePreview.append(image, meta);
}


/* =========================================================
   IMAGE VALIDATION
========================================================= */

function validateImage(file) {

    if (!file) {
        showError("Please select a disaster image.");
        return false;
    }

    if (!ALLOWED_TYPES.includes(file.type)) {

        showError(
            "Invalid image format. Please select JPG, PNG or WEBP."
        );

        return false;
    }

    if (file.size > MAX_FILE_SIZE) {

        showError(
            "Image size must be below 10 MB."
        );

        return false;
    }

    if (file.size === 0) {

        showError(
            "The selected image is empty. Please select another image."
        );

        return false;
    }

    return true;
}


/* =========================================================
   IMAGE INPUT CHANGE
========================================================= */

imageInput.addEventListener("change", function () {

    hideError();

    const file = this.files[0];

    if (!file) {
        return;
    }

    if (!validateImage(file)) {

        imageInput.value = "";

        clearImagePreview();

        return;
    }

    displayImagePreview(file);
});


/* =========================================================
   DRAG AND DROP IMAGE UPLOAD
========================================================= */

uploadArea.addEventListener("dragover", function (event) {

    event.preventDefault();

    uploadArea.classList.add("drag-active");

});

uploadArea.addEventListener("dragleave", function () {

    uploadArea.classList.remove("drag-active");

});

uploadArea.addEventListener("drop", function (event) {

    event.preventDefault();

    uploadArea.classList.remove("drag-active");

    const file = event.dataTransfer.files[0];

    if (!file) {
        return;
    }

    if (!validateImage(file)) {
        return;
    }

    const transfer = new DataTransfer();

    transfer.items.add(file);

    imageInput.files = transfer.files;

    displayImagePreview(file);

    hideError();

});


/* =========================================================
   DESCRIPTION CHARACTER COUNTER
========================================================= */

function updateDescriptionCount() {

    const counter =
        document.getElementById("descriptionCount");

    if (!counter) {
        return;
    }

    const length = descriptionInput.value.length;

    counter.textContent = length + " / 500";

}

descriptionInput.addEventListener(
    "input",
    updateDescriptionCount
);

updateDescriptionCount();


/* =========================================================
   SIDEBAR AND PAGE SHORTCUT NAVIGATION
========================================================= */

const pageMap = {
    "#top": "overviewPage",
    "#assessment": "assessmentPage",
    "#resultsSection": "resultsPage",
    "#reviewDashboard": "reviewPage",
    "#modelDashboard": "modelPage",
    "#about": "aboutPage"
};

function showAppPage(hash) {
    const normalizedHash = pageMap[hash] ? hash : "#top";
    const pageId = pageMap[normalizedHash];

    document.querySelectorAll(".page-view").forEach(page => {
        page.hidden = page.id !== pageId;
    });

    document.querySelectorAll(".side-nav .nav-link").forEach(link => {
        link.classList.toggle("active", link.getAttribute("href") === normalizedHash);
    });

    if (window.location.hash !== normalizedHash) {
        history.replaceState(null, "", normalizedHash);
    }

    if (normalizedHash === "#reviewDashboard") loadReviewDashboard();
    window.scrollTo({ top: 0, behavior: "smooth" });
}

// Supports sidebar navigation and feature links on the Overview page.
document.addEventListener("click", function (event) {
    const link = event.target.closest('a[href^="#"]');
    if (!link) return;
    const hash = link.getAttribute("href");
    if (!pageMap[hash]) return;
    event.preventDefault();
    showAppPage(hash);
});

window.addEventListener("hashchange", function () {
    showAppPage(window.location.hash || "#top");
});

showAppPage(window.location.hash || "#top");


/* =========================================================
   PROBABILITY VALIDATION
========================================================= */

function validateProbabilityMap(probabilities) {

    if (
        !probabilities ||
        typeof probabilities !== "object" ||
        Array.isArray(probabilities)
    ) {

        throw new Error(
            "Prediction confidence values are missing."
        );

    }

    const entries = Object.entries(probabilities);

    if (entries.length === 0) {

        throw new Error(
            "Prediction confidence values are empty."
        );

    }

    for (const [label, probability] of entries) {

        const value = Number(probability);

        if (
            !label ||
            !Number.isFinite(value) ||
            value < 0 ||
            value > 1
        ) {

            throw new Error(
                "Invalid prediction confidence values."
            );

        }

    }

}


/* =========================================================
   API RESPONSE VALIDATION
========================================================= */

function validatePredictionResponse(data) {

    if (
        !data ||
        typeof data !== "object" ||
        Array.isArray(data)
    ) {

        throw new Error(
            "Invalid response received from the server."
        );

    }

    if (data.success !== true) {

        throw new Error(
            data.error || "Prediction was not completed successfully."
        );

    }

    if (
        typeof data.assessment_id !== "string" ||
        data.assessment_id.trim() === ""
    ) {
        throw new Error(
            "Assessment ID is missing. Please ensure the updated Flask app.py is running."
        );
    }

    const predictions = data.predictions;
    const response = data.emergency_response;

    if (!predictions || typeof predictions !== "object") {

        throw new Error(
            "Prediction results are missing."
        );

    }

    if (!response || typeof response !== "object") {

        throw new Error(
            "Emergency response information is missing."
        );

    }

    const requiredFields = [
        "image_prediction",
        "text_prediction",
        "fusion_prediction",
        "humanitarian_category"
    ];

    for (const field of requiredFields) {

        if (
            typeof predictions[field] !== "string" ||
            predictions[field].trim() === ""
        ) {

            throw new Error(
                "Invalid prediction result: " + field
            );

        }

    }

    validateProbabilityMap(
        predictions.image_probabilities
    );

    validateProbabilityMap(
        predictions.fusion_probabilities
    );

    if (
        typeof response.priority !== "string" ||
        response.priority.trim() === ""
    ) {

        throw new Error(
            "Emergency priority information is invalid."
        );

    }

    return true;

}


/* =========================================================
   FORM SUBMISSION
========================================================= */

assessmentForm.addEventListener("submit", async function (event) {

    event.preventDefault();

    hideError();

    resultsSection.hidden = true;

    currentAssessmentId = null;
    resetHumanReview();

    const image = imageInput.files[0];

    const description = descriptionInput.value.trim();

    const location = locationInput.value.trim();

    /* Validate image */

    if (!validateImage(image)) {
        return;
    }

    /* Validate description */

    if (!description) {

        showError(
            "Please enter a disaster incident description."
        );

        descriptionInput.focus();

        return;
    }

    if (description.length > 500) {

        showError(
            "Description cannot exceed 500 characters."
        );

        return;
    }

    /* Prepare request */

    const formData = new FormData();

    formData.append("image", image);

    formData.append("description", description);

    // Optional location. Existing prediction logic does not use it.
    if (location) {
        formData.append("location", location);
    }

    /* Loading state */

    setLoadingState(true);

    try {

        const response = await fetch("/predict", {

            method: "POST",

            body: formData

        });

        let data;

        try {

            data = await response.json();

        } catch (parseError) {

            throw new Error(
                "The server returned an invalid response. Please try again."
            );

        }

        if (!response.ok) {

            throw new Error(

                data && typeof data.error === "string"

                    ? data.error

                    : "Prediction failed. Please try again."

            );

        }

        // Validate the original backend response
        validatePredictionResponse(data);

        // Display assessment results
        displayResults(data, location);

        // Initialize human review for this assessment
        initializeHumanReview(
            data.assessment_id,
            data.review_status || "Pending Review"
        );

    } catch (error) {

        console.error(
            "DisasterSense AI assessment error:",
            error
        );

        showError(

            error.message ||
            "An unexpected error occurred. Please try again."

        );

    } finally {

        setLoadingState(false);

    }

});


/* =========================================================
   LOADING STATE
========================================================= */

function setLoadingState(isLoading) {

    analyzeButton.disabled = isLoading;

    const label = analyzeButton.children[1];

    if (label) {

        label.textContent = isLoading
            ? "Analyzing Disaster..."
            : "Analyze Disaster";

    }

    loadingMessage.hidden = !isLoading;

}



/* =========================================================
   HUMAN VERIFICATION / REVIEW
========================================================= */

function initializeHumanReview(assessmentId, status) {

    currentAssessmentId = assessmentId;
    reviewRequestInProgress = false;

    updateReviewStatus(status || "Pending Review");
    showReviewMessage("");
    setReviewButtonsDisabled(false);

}


function resetHumanReview() {

    reviewRequestInProgress = false;
    updateReviewStatus("Pending Review");
    showReviewMessage("");
    setReviewButtonsDisabled(true);

}


function updateReviewStatus(status) {

    if (!reviewStatusElement) {
        return;
    }

    reviewStatusElement.textContent = status;
    reviewStatusElement.classList.remove("pending", "confirmed", "flagged");

    if (status === "Confirmed") {
        reviewStatusElement.classList.add("confirmed");
    } else if (status === "Flagged for Review") {
        reviewStatusElement.classList.add("flagged");
    } else {
        reviewStatusElement.classList.add("pending");
    }

}


function setReviewButtonsDisabled(disabled) {

    if (confirmAssessmentButton) {
        confirmAssessmentButton.disabled = disabled;
    }

    if (flagAssessmentButton) {
        flagAssessmentButton.disabled = disabled;
    }

}


function showReviewMessage(message, isError = false) {

    if (!reviewMessageElement) {
        return;
    }

    reviewMessageElement.textContent = message;
    reviewMessageElement.style.color = isError ? "#fca5a5" : "#aabbd0";

}


async function submitHumanReview(action) {

    if (!currentAssessmentId) {
        showReviewMessage(
            "No assessment is available to review. Please analyze an image first.",
            true
        );
        return;
    }

    if (reviewRequestInProgress) {
        return;
    }

    reviewRequestInProgress = true;
    setReviewButtonsDisabled(true);
    showReviewMessage("Saving your review decision...");

    const button = action === "confirm"
        ? confirmAssessmentButton
        : flagAssessmentButton;

    const originalButtonText = button ? button.textContent : "";

    if (button) {
        button.textContent = action === "confirm"
            ? "Saving confirmation..."
            : "Submitting flag...";
    }

    let savedSuccessfully = false;

    try {

        const response = await fetch(
            "/review/" + encodeURIComponent(currentAssessmentId),
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ action: action })
            }
        );

        let data;

        try {
            data = await response.json();
        } catch (parseError) {
            throw new Error("The server returned an invalid review response.");
        }

        if (!response.ok || !data || data.success !== true) {
            throw new Error(
                data && typeof data.error === "string"
                    ? data.error
                    : "Unable to save the review decision. Please try again."
            );
        }

        updateReviewStatus(data.review_status);
        showReviewMessage(
            data.message || "Review decision saved successfully."
        );
        savedSuccessfully = true;

    } catch (error) {

        console.error("Human review submission error:", error);
        showReviewMessage(
            error.message || "Unable to save the review decision.",
            true
        );

    } finally {

        reviewRequestInProgress = false;

        if (button) {
            button.textContent = originalButtonText;
        }

        setReviewButtonsDisabled(savedSuccessfully);

    }

}


if (confirmAssessmentButton) {
    confirmAssessmentButton.addEventListener("click", function () {
        submitHumanReview("confirm");
    });
}

if (flagAssessmentButton) {
    flagAssessmentButton.addEventListener("click", function () {
        submitHumanReview("flag");
    });
}


/* =========================================================
   DISPLAY ASSESSMENT RESULTS
========================================================= */

function displayResults(data, submittedLocation = "") {

    const predictions = data.predictions;

    const response = data.emergency_response;

    /* -----------------------------------------
       Prediction labels
    ----------------------------------------- */

    setText(
        "imagePrediction",
        formatLabel(predictions.image_prediction)
    );

    setText(
        "textPrediction",
        formatLabel(predictions.text_prediction)
    );

    setText(
        "fusionPrediction",
        formatLabel(predictions.fusion_prediction)
    );

    setText(
        "fusionCardPrediction",
        formatLabel(predictions.fusion_prediction)
    );

    setText(
        "humanitarianCategory",
        formatLabel(predictions.humanitarian_category)
    );

    /* -----------------------------------------
       Confidence values
    ----------------------------------------- */

    const imageConfidence = getMaximumProbability(
        predictions.image_probabilities
    );

    const textConfidence = getMaximumProbability(
        predictions.text_probabilities
    );

    const fusionConfidence = getConfidenceValue(
        response.confidence,
        predictions.fusion_probabilities
    );

    setText(
        "imageModelConfidence",
        formatConfidence(imageConfidence)
    );

    setText(
        "textModelConfidence",
        formatConfidence(textConfidence)
    );

    setText(
        "fusionConfidence",
        formatConfidence(fusionConfidence)
    );

    setText(
        "fusionCardConfidence",
        formatConfidence(fusionConfidence)
    );

    /* -----------------------------------------
       Confidence bars
    ----------------------------------------- */

    setBar(
        "imageConfidenceBar",
        imageConfidence
    );

    setBar(
        "textConfidenceBar",
        textConfidence
    );

    setBar(
        "fusionConfidenceBar",
        fusionConfidence
    );

    /* -----------------------------------------
       Emergency priority
    ----------------------------------------- */

    setText(
        "priorityResult",
        formatLabel(response.priority)
    );

    /* -----------------------------------------
       Emergency explanation
    ----------------------------------------- */

    const explanation = [];

    if (response.recommended_action) {

        explanation.push(
            "Recommended action: " + response.recommended_action
        );

    }

    if (response.reason) {

        explanation.push(
            "Reason: " + response.reason
        );

    }

    if (response.confidence !== undefined) {

        explanation.push(
            "Response confidence: " +
            formatConfidence(response.confidence)
        );

    }

    setText(
        "priorityExplanation",
        explanation.join(" ")
    );

    /* -----------------------------------------
       Optional location
    ----------------------------------------- */

    // Location is displayed as submitted context only.
    // It is not used to modify model predictions.

    updateLocationEvidence(submittedLocation);

    /* -----------------------------------------
       Model disagreement
    ----------------------------------------- */

    displayConsistencyWarning(
        predictions.image_prediction,
        predictions.text_prediction
    );

    /* -----------------------------------------
       Probability distributions
    ----------------------------------------- */

    displayImageProbabilities(
        predictions.image_probabilities
    );

    displayProbabilities(
        predictions.fusion_probabilities
    );

    /* -----------------------------------------
       Additional MobileNetV2 assessment
    ----------------------------------------- */

    displayGPUAssessment(
        predictions.gpu_image_assessment,
        predictions.fusion_prediction
    );

    /* -----------------------------------------
       Evidence explanation
    ----------------------------------------- */

    displayAssessmentEvidence(
        predictions,
        response,
        imageConfidence,
        textConfidence,
        fusionConfidence
    );

    /* -----------------------------------------
       Reveal results on their separate page
    ----------------------------------------- */

    resultsSection.hidden = false;

    showAppPage("#resultsSection");

    resultsSection.scrollIntoView({

        behavior: "smooth",

        block: "start"

    });

}


/* =========================================================
   CONFIDENCE HELPERS
========================================================= */

function getMaximumProbability(probabilities) {

    if (
        !probabilities ||
        typeof probabilities !== "object"
    ) {

        return null;

    }

    const values = Object.values(probabilities)
        .map(Number)
        .filter(value =>
            Number.isFinite(value) &&
            value >= 0 &&
            value <= 1
        );

    if (values.length === 0) {
        return null;
    }

    return Math.max(...values);

}


function getConfidenceValue(value, probabilities) {

    const confidence = Number(value);

    if (
        value !== undefined &&
        value !== null &&
        value !== "" &&
        Number.isFinite(confidence) &&
        confidence >= 0 &&
        confidence <= 1
    ) {

        return confidence;

    }

    return getMaximumProbability(probabilities);

}


function formatConfidence(value) {

    if (
        value === null ||
        value === undefined ||
        !Number.isFinite(Number(value))
    ) {

        return "Not available";

    }

    const confidence = Number(value);

    if (confidence < 0 || confidence > 1) {
        return "Not available";
    }

    return (confidence * 100).toFixed(2) + "%";

}


/* =========================================================
   CONFIDENCE BAR
========================================================= */

function setBar(elementId, value) {

    const element = document.getElementById(elementId);

    if (!element) {
        return;
    }

    if (
        value === null ||
        value === undefined ||
        !Number.isFinite(Number(value))
    ) {

        element.style.width = "0%";

        return;

    }

    const percentage = Math.max(
        0,
        Math.min(100, Number(value) * 100)
    );

    element.style.width = percentage + "%";

}


/* =========================================================
   MODEL CONSISTENCY WARNING
========================================================= */

function displayConsistencyWarning(
    imagePrediction,
    textPrediction
) {

    const warningElement =
        document.getElementById("consistencyWarning");

    if (imagePrediction !== textPrediction) {

        warningElement.textContent =
            "Model disagreement detected. The image model predicts " +
            formatLabel(imagePrediction) +
            ", while the text model predicts " +
            formatLabel(textPrediction) +
            ". The fused result should be reviewed by a human before action.";

        warningElement.hidden = false;

    } else {

        warningElement.textContent = "";

        warningElement.hidden = true;

    }

}


/* =========================================================
   GPU / MOBILENETV2 ASSESSMENT
========================================================= */

function displayGPUAssessment(assessment, fusionPrediction) {

    const relevanceElement =
        document.getElementById("imageRelevance");

    const relevanceConfidenceElement =
        document.getElementById("imageRelevanceConfidence");

    const damageElement =
        document.getElementById("mobileDamagePrediction");

    const damageConfidenceElement =
        document.getElementById("mobileDamageConfidence");

    const warningElement =
        document.getElementById("gpuConsistencyWarning");

    /* Reset previous results */

    relevanceElement.textContent = "-";

    relevanceConfidenceElement.textContent = "";

    damageElement.textContent = "-";

    damageConfidenceElement.textContent = "";

    warningElement.textContent = "";

    warningElement.hidden = true;

    /* Handle unavailable assessment */

    if (!assessment || !assessment.success) {

        relevanceElement.textContent = "Unavailable";

        damageElement.textContent = "Unavailable";

        warningElement.textContent =
            "Additional MobileNetV2 assessment is unavailable. " +
            "The original assessment results are displayed separately.";

        warningElement.hidden = false;

        return;

    }

    const relevance = assessment.relevance;

    const damage = assessment.damage;

    /* Image relevance */

    if (
        relevance &&
        typeof relevance.predicted_class === "string"
    ) {

        relevanceElement.textContent =
            formatLabel(relevance.predicted_class);

        relevanceConfidenceElement.textContent =
            "Confidence: " +
            formatConfidence(relevance.confidence);

    }

    /* Damage assessment */

    if (
        damage &&
        typeof damage.damage_level === "string"
    ) {

        damageElement.textContent =
            formatLabel(damage.damage_level);

        damageConfidenceElement.textContent =
            "Confidence: " +
            formatConfidence(damage.confidence);

    }

    /* Uncertainty and disagreement checks */

    const notInformative =
        relevance &&
        relevance.predicted_class === "not_informative";

    const uncertainDamage =
        damage &&
        damage.is_uncertain;

    const damageDisagreement =
        damage &&
        fusionPrediction &&
        damage.damage_level &&
        damage.damage_level !== fusionPrediction;

    const warnings = [];

    if (notInformative) {

        warnings.push(
            "The image relevance model classified the image as not informative."
        );

    }

    if (uncertainDamage) {

        warnings.push(
            "The MobileNetV2 damage model reported an uncertain prediction."
        );

    }

    if (damageDisagreement) {

        warnings.push(
            "MobileNetV2 damage prediction differs from the original fusion prediction."
        );

    }

    if (warnings.length > 0) {

        warningElement.textContent =
            warnings.join(" ") +
            " Human verification is recommended.";

        warningElement.hidden = false;

    }

}


/* =========================================================
   IMAGE PROBABILITY DISTRIBUTION
========================================================= */

function displayImageProbabilities(probabilities) {

    renderProbabilityBars(
        "imageProbabilityResults",
        probabilities
    );

}


/* =========================================================
   FUSION PROBABILITY DISTRIBUTION
========================================================= */

function displayProbabilities(probabilities) {

    renderProbabilityBars(
        "probabilityResults",
        probabilities
    );

}


/* =========================================================
   COMMON PROBABILITY BAR RENDERER
========================================================= */

function renderProbabilityBars(containerId, probabilities) {

    const container = document.getElementById(containerId);

    container.replaceChildren();

    if (
        !probabilities ||
        typeof probabilities !== "object"
    ) {

        return;

    }

    Object.entries(probabilities).forEach(
        ([label, probability]) => {

            const percentage = Math.max(
                0,
                Math.min(100, Number(probability) * 100)
            );

            const row = document.createElement("div");

            row.className = "probability-row";

            /* Label and percentage */

            const info = document.createElement("div");

            info.className = "probability-info";

            const name = document.createElement("span");

            name.textContent = formatLabel(label);

            const value = document.createElement("strong");

            value.textContent =
                percentage.toFixed(2) + "%";

            info.append(name, value);

            /* Progress bar */

            const track = document.createElement("div");

            track.className = "progress-track";

            const fill = document.createElement("div");

            fill.className = "progress-fill";

            fill.style.width = percentage + "%";

            track.appendChild(fill);

            row.append(info, track);

            container.appendChild(row);

        }
    );

}


/* =========================================================
   AI ASSESSMENT EVIDENCE
========================================================= */

function displayAssessmentEvidence(
    predictions,
    response,
    imageConfidence,
    textConfidence,
    fusionConfidence
) {

    const evidenceList =
        document.getElementById("assessmentEvidence");

    evidenceList.replaceChildren();

    /* Image model evidence */

    addEvidence(
        evidenceList,
        "Image model predicted " +
        formatLabel(predictions.image_prediction) +
        " with confidence " +
        formatConfidence(imageConfidence) + "."
    );

    /* Text model evidence */

    addEvidence(
        evidenceList,
        "Text model predicted " +
        formatLabel(predictions.text_prediction) +
        " with confidence " +
        formatConfidence(textConfidence) + "."
    );

    /* Fusion evidence */

    addEvidence(
        evidenceList,
        "The fused model selected " +
        formatLabel(predictions.fusion_prediction) +
        " with confidence " +
        formatConfidence(fusionConfidence) + "."
    );

    /* Agreement evidence */

    if (
        predictions.image_prediction !==
        predictions.text_prediction
    ) {

        addEvidence(
            evidenceList,
            "The image and text models disagree. " +
            "The assessment requires human verification."
        );

    } else {

        addEvidence(
            evidenceList,
            "The image and text models produced matching predictions."
        );

    }

    /* Humanitarian category */

    addEvidence(
        evidenceList,
        "Humanitarian category: " +
        formatLabel(predictions.humanitarian_category) + "."
    );

    /* Optional location context */

    const location = locationInput.value.trim();

    if (location) {

        addEvidence(
            evidenceList,
            "Submitted incident location: " +
            location +
            ". This is contextual information and was not used to change model predictions."
        );

    }

}


/* =========================================================
   ADD EVIDENCE ITEM SAFELY
========================================================= */

function addEvidence(container, message) {

    const item = document.createElement("li");

    item.textContent = message;

    container.appendChild(item);

}


/* =========================================================
   OPTIONAL LOCATION DISPLAY
========================================================= */

function updateLocationEvidence(location) {

    const existing = document.getElementById(
        "submittedLocation"
    );

    if (existing) {

        existing.textContent = location || "Not provided";

    }

}


/* =========================================================
   FORMAT LABELS
========================================================= */

function formatLabel(value) {

    if (
        typeof value !== "string" ||
        !value.trim()
    ) {

        return "Not available";

    }

    return value
        .replaceAll("_", " ")
        .replace(/\b\w/g, letter =>
            letter.toUpperCase()
        );

}


/* =========================================================
   SAFE DOM TEXT HELPER
========================================================= */

function setText(elementId, value) {

    const element = document.getElementById(elementId);

    if (!element) {
        return;
    }

    element.textContent = value;

}


/* =========================================================
   ERROR HANDLING
========================================================= */

function showError(message) {

    errorMessage.textContent = message;

    errorMessage.hidden = false;

    errorMessage.scrollIntoView({

        behavior: "smooth",

        block: "nearest"

    });

}


function hideError() {

    errorMessage.textContent = "";

    errorMessage.hidden = true;

}

/* =========================================================
   HUMAN REVIEW DASHBOARD
========================================================= */

async function loadReviewDashboard() {

    const totalElement = document.getElementById("totalReviews");
    const confirmedElement = document.getElementById("confirmedReviews");
    const flaggedElement = document.getElementById("flaggedReviews");
    const pendingElement = document.getElementById("pendingReviews");

    const recordsBody = document.getElementById("reviewRecordsBody");
    const messageElement = document.getElementById("reviewDashboardMessage");

    if (!recordsBody) return;

    if (messageElement) {
        messageElement.textContent = "Loading review records...";
    }

    try {

        const response = await fetch("/api/reviews");

        const data = await response.json();

        if (!response.ok || data.success !== true) {
            throw new Error(data.error || "Unable to load review records.");
        }

        // Update summary cards
        if (totalElement) {
            totalElement.textContent = data.summary.total;
        }

        if (confirmedElement) {
            confirmedElement.textContent = data.summary.confirmed;
        }

        if (flaggedElement) {
            flaggedElement.textContent = data.summary.flagged;
        }

        if (pendingElement) {
            pendingElement.textContent = data.summary.pending;
        }

        // Clear previous records
        recordsBody.replaceChildren();

        if (!data.records || data.records.length === 0) {

            const row = document.createElement("tr");
            const cell = document.createElement("td");

            cell.colSpan = 4;
            cell.textContent = "No assessment records available.";

            row.appendChild(cell);
            recordsBody.appendChild(row);

        } else {

            data.records.forEach(record => {

                const row = document.createElement("tr");

                const values = [
                    record.assessment_id,
                    record.review_status,
                    record.created_at,
                    record.reviewed_at || "Not reviewed"
                ];

                values.forEach(value => {

                    const cell = document.createElement("td");

                    cell.textContent = value;

                    row.appendChild(cell);

                });

                recordsBody.appendChild(row);

            });

        }

        if (messageElement) {
            messageElement.textContent =
                "Review dashboard updated successfully.";
        }

    } catch (error) {

        console.error("Review dashboard error:", error);

        if (messageElement) {
            messageElement.textContent = error.message;
        }

        recordsBody.replaceChildren();

        const row = document.createElement("tr");
        const cell = document.createElement("td");

        cell.colSpan = 4;
        cell.textContent = "Unable to load review records.";

        row.appendChild(cell);
        recordsBody.appendChild(row);

    }
}


// Refresh button
const refreshReviewsButton =
    document.getElementById("refreshReviewsButton");

if (refreshReviewsButton) {

    refreshReviewsButton.addEventListener("click", function () {
        loadReviewDashboard();
    });

}


/* =========================================================
   INITIALIZATION
========================================================= */

document.addEventListener("DOMContentLoaded", function () {

    updateDescriptionCount();

    resultsSection.hidden = true;

    loadingMessage.hidden = true;

    errorMessage.hidden = true;

    console.log(
        "DisasterSense AI frontend initialized successfully."
    );

});