const FEATURES = [
    { key: "Gender", text: "What is your gender?", type: "radio", options: [{label: "Male", value: 1}, {label: "Female", value: 0}, {label: "Other", value: 2}] },
    { key: "Age", text: "What is your age?", type: "number", min: 10, max: 100 },
    { key: "In the last three months, has there been a time when nothing was fun for you and you just weren't interested in anything?", text: "In the last three months, has there been a time when nothing was fun for you and you just weren't interested in anything?", type: "standard" },
    { key: "In the last three months, has there been a time when you had less energy than you usually do?", text: "In the last three months, has there been a time when you had less energy than you usually do?", type: "standard" },
    { key: "In the last three months, has there been a time when you felt you couldn't do anything well or that you weren't as good-looking or as smart as other people?", text: "In the last three months, has there been a time when you felt you couldn't do anything well or that you weren't as good-looking or as smart as other people?", type: "standard" },
    { key: "In the last three months, has there been a time when you thought seriously about killing yourself?", text: "In the last three months, has there been a time when you thought seriously about killing yourself?", type: "yes_no" },
    { key: "Have you tried to kill yourself in the last year?", text: "Have you tried to kill yourself in the last year?", type: "yes_no" },
    { key: "In the last three months, has there been a time when doing even little things made you feel really tired?", text: "In the last three months, has there been a time when doing even little things made you feel really tired?", type: "standard" },
    { key: "In the last three months, has there been a time when you couldn't think as clearly or as fast as usual?", text: "In the last three months, has there been a time when you couldn't think as clearly or as fast as usual?", type: "standard" },
    { key: "In the last three months, has there been a time when you were easily annoyed or irritable, or often in a bad mood, so that even little things would make you mad?", text: "In the last three months, has there been a time when you were easily annoyed or irritable, or often in a bad mood, so that even little things would make you mad?", type: "standard" }
];

const STANDARD_OPTIONS = [
    { label: "Not at all", value: 0 },
    { label: "Several days", value: 1 },
    { label: "More than half the days", value: 2 },
    { label: "Nearly every day", value: 3 }
];

const YES_NO_OPTIONS = [
    { label: "No", value: 0 },
    { label: "Yes", value: 3 }
];

function getOptionsForQuestion(type) {
    if (type === "standard") return STANDARD_OPTIONS;
    if (type === "yes_no") return YES_NO_OPTIONS;
    return [];
}

let currentQuestion = 0;
let answers = {};
let chartInstance = null;

// Screens
const welcomeScreen = document.getElementById('welcome-screen');
const questionScreen = document.getElementById('question-screen');
const loadingScreen = document.getElementById('loading-screen');
const resultScreen = document.getElementById('result-screen');

// Elements
const qText = document.getElementById('question-text');
const optContainer = document.getElementById('options-container');
const progressFill = document.getElementById('progress-fill');
const prevBtn = document.getElementById('prev-btn');
const nextBtn = document.getElementById('next-btn');

function startAssessment() {
    welcomeScreen.classList.remove('active');
    welcomeScreen.classList.add('hidden');
    questionScreen.classList.remove('hidden');
    questionScreen.classList.add('active');
    showQuestion(0);
}

function showQuestion(index) {
    currentQuestion = index;
    const featureData = FEATURES[index];
    qText.textContent = featureData.text;
    
    // Update progress
    const progress = ((index) / FEATURES.length) * 100;
    progressFill.style.width = `${progress}%`;
    
    // Render options
    optContainer.innerHTML = '';
    const featureName = featureData.key;
    
    if (featureData.type === "number") {
        const input = document.createElement('input');
        input.type = 'number';
        input.min = featureData.min;
        input.max = featureData.max;
        input.placeholder = "Enter your age";
        input.className = 'custom-input glass';
        
        if (answers[featureName] !== undefined) {
            input.value = answers[featureName];
        }
        
        input.oninput = (e) => {
            if (e.target.value !== "") {
                answers[featureName] = parseFloat(e.target.value);
                nextBtn.disabled = false;
            } else {
                nextBtn.disabled = true;
            }
        };
        
        optContainer.appendChild(input);
        nextBtn.disabled = answers[featureName] === undefined;
        
    } else {
        const options = featureData.options || getOptionsForQuestion(featureData.type);
        options.forEach((opt) => {
            const label = document.createElement('label');
            label.className = 'option-label';
            
            const radio = document.createElement('input');
            radio.type = 'radio';
            radio.name = 'question';
            radio.value = opt.value;
            
            // Restore previous answer if exists
            if (answers[featureName] !== undefined && answers[featureName] === opt.value) {
                radio.checked = true;
                label.classList.add('selected');
            }
            
            radio.onchange = (e) => {
                document.querySelectorAll('.option-label').forEach(el => el.classList.remove('selected'));
                label.classList.add('selected');
                answers[featureName] = parseFloat(e.target.value);
                nextBtn.disabled = false;
            };
            
            label.appendChild(radio);
            label.appendChild(document.createTextNode(opt.label));
            optContainer.appendChild(label);
        });
        nextBtn.disabled = answers[featureName] === undefined;
    }
    
    // Handle buttons
    prevBtn.disabled = index === 0;
    
    if (index === FEATURES.length - 1) {
        nextBtn.textContent = 'Submit';
    } else {
        nextBtn.textContent = 'Next';
    }
}

function prevQuestion() {
    if (currentQuestion > 0) showQuestion(currentQuestion - 1);
}

function nextQuestion() {
    if (currentQuestion < FEATURES.length - 1) {
        showQuestion(currentQuestion + 1);
    } else {
        submitAssessment();
    }
}

async function submitAssessment() {
    questionScreen.classList.remove('active');
    questionScreen.classList.add('hidden');
    
    loadingScreen.classList.remove('hidden');
    loadingScreen.classList.add('active');
    
    // Provide default for un-asked categorical column 'Branch'
    answers['Branch'] = 1; 

    try {
        const response = await fetch('/predict', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ answers: answers })
        });
        
        const data = await response.json();
        renderResults(data);
    } catch (error) {
        console.error("Error connecting to backend", error);
        alert("Failed to connect to the backend. Please make sure the FastAPI server is running.");
        location.reload();
    }
}

function getColorForSeverity(label) {
    if (label === 'Low') return '#10b981'; // Green
    if (label === 'Mild') return '#f59e0b'; // Yellow
    if (label === 'Moderate') return '#f97316'; // Orange
    if (label === 'High') return '#ef4444'; // Red
    return '#94a3b8';
}

function renderResults(data) {
    loadingScreen.classList.remove('active');
    loadingScreen.classList.add('hidden');
    
    resultScreen.classList.remove('hidden');
    resultScreen.classList.add('active');
    
    document.getElementById('final-decision').textContent = data.final_decision;
    
    const severityBadge = document.getElementById('severity-label');
    severityBadge.textContent = `${data.likelihood}% Risk Label: ${data.severity_label}`;
    severityBadge.style.color = getColorForSeverity(data.severity_label);
    
    document.getElementById('model-kmeans').textContent = data.predictions.KMeans_KNN;
    document.getElementById('model-hier').textContent = data.predictions.Hierarchical_KNN;
    document.getElementById('model-dbscan').textContent = data.predictions.DBSCAN_KNN;
    
    document.getElementById('model-kmeans').style.color = getColorForSeverity(data.predictions.KMeans_KNN);
    document.getElementById('model-hier').style.color = getColorForSeverity(data.predictions.Hierarchical_KNN);
    document.getElementById('model-dbscan').style.color = getColorForSeverity(data.predictions.DBSCAN_KNN);
    
    document.getElementById('support-message-text').textContent = data.supportive_message;
    
    renderChart(data.chart_data);
}

function renderChart(chartData) {
    const ctx = document.getElementById('likelihoodChart').getContext('2d');
    
    if (chartInstance) {
        chartInstance.destroy();
    }
    
    Chart.defaults.color = '#1e293b'; // Darker text for white theme
    Chart.defaults.font.family = "'Outfit', sans-serif";
    
    chartInstance = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: chartData.labels,
            datasets: [{
                label: 'Depression Likelihood Score (%)',
                data: chartData.data,
                backgroundColor: [
                    'rgba(75, 122, 90, 0.8)', // Mist Green Accent
                    'rgba(75, 122, 90, 0.3)',
                    'rgba(75, 122, 90, 0.3)',
                    'rgba(75, 122, 90, 0.3)'
                ],
                borderColor: [
                    'rgba(75, 122, 90, 1)',
                    'rgba(75, 122, 90, 0.8)',
                    'rgba(75, 122, 90, 0.8)',
                    'rgba(75, 122, 90, 0.8)'
                ],
                borderWidth: 1,
                borderRadius: 8
            }]
        },
        options: {
            responsive: true,
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    grid: { color: 'rgba(75, 122, 90, 0.2)' }
                },
                x: {
                    grid: { display: false }
                }
            },
            plugins: {
                legend: { display: false }
            }
        }
    });
}
