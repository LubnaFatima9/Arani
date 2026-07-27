# 🎯 Face Recognition Evaluation System

## What's Been Implemented

### ✅ 1. **Faster Detection Speed**
- **Before**: Detection every 30-90 frames (1-3 seconds)
- **After**: Detection every 5-20 frames (0.17-0.67 seconds)
- **Impact**: Much better tracking for fast-moving people

### ✅ 2. **Complete Evaluation Pipeline**
Backend evaluation system with:
- **Excel Ground Truth Parser**: Reads your "Person 1", "Person 2", etc. with timestamps
- **Video Processor**: Processes evaluation video, extracts all predictions with timestamps
- **Prediction Matcher**: Matches predictions to ground truth using timestamp tolerance (default: 2 seconds)
- **74×74 Confusion Matrix Generator**: Shows who was predicted as whom
- **Accuracy Metrics Calculator**: Overall accuracy, precision, recall, F1-score, detection rate
- **Multi-Format Export**: PDF (detailed), Excel (multiple sheets), JSON, CSV

### ✅ 3. **Frontend Evaluation UI**
New "Evaluation" tab with:
- Upload evaluation video
- Upload Excel ground truth file
- Set timestamp tolerance
- View real-time metrics (accuracy, detection rate, F1-score, confidence)
- Interactive confusion matrix visualization
- Download all reports (PDF, Excel, JSON, annotated video)

## 📝 How to Use

### Step 1: Prepare Your Files
You've already done this! ✅
- ✅ Registered 74 faces in Face Registry (Person 1, Person 2, ..., Person 74)
- ✅ Created Excel file (`Arani_excel.xls`) with two columns:
  - Column 1: Person name (Person 1, Person 2, etc.)
  - Column 2: Timestamp when they cross the boundary line

### Step 2: Run Evaluation
1. **Open the frontend** (already running?)
2. **Click "Evaluation" tab** (new purple tab at the top)
3. **Upload evaluation video** (74 subjects, 2m 1s duration)
4. **Upload Excel file** (`Arani_excel.xls` from backend folder)
5. **Adjust tolerance** (default: 2.0 seconds - how close predictions need to be to ground truth)
6. **Click "Run Evaluation"**

### Step 3: Wait for Processing
The system will:
1. Upload files to backend
2. Process video frame-by-frame (you'll see progress)
3. Extract all face predictions with timestamps
4. Match predictions to ground truth
5. Generate confusion matrix
6. Calculate all metrics
7. Create PDF, Excel, JSON reports

**Expected time**: 3-5 minutes for a 2-minute video

### Step 4: Review Results
After processing, you'll see:

#### **Quick Metrics** (colored cards)
- Overall Accuracy (green)
- Detection Rate (blue)
- F1-Score Macro (purple)
- Average Confidence (orange)

#### **Detailed Metrics Table**
- Precision (Macro & Weighted)
- Recall (Macro & Weighted)
- Total Entries / Detected / Missed
- Number of predictions

#### **Confusion Matrix Heatmap**
- 74×74 matrix with color-coded predictions
- Darker blue = more predictions
- Diagonal = correct predictions
- Off-diagonal = misclassifications

#### **Download Reports**
- **PDF Report**: Most detailed, includes confusion matrix, all metrics, top/bottom performers
- **Excel Report**: 5 sheets (Confusion Matrix, Predictions, Overall Metrics, Per-Person Metrics, Ground Truth)
- **JSON Data**: Raw data for further analysis
- **Annotated Video**: Original video with bounding boxes and predictions drawn

## 📊 Excel Report Structure

### Sheet 1: Confusion Matrix
- 74×74 table
- Rows = Ground Truth (actual person)
- Columns = Predicted Person
- Cell values = number of times that prediction happened

### Sheet 2: Predictions
- All matched predictions with columns:
  - ground_truth (Person from Excel)
  - predicted (Person from model)
  - confidence (recognition confidence)
  - gt_timestamp (timestamp from Excel)
  - pred_timestamp (timestamp from video)
  - time_diff (how far predictions were from ground truth)
  - match_quality (excellent < 0.5s, good < 1.0s, fair < 2.0s, missed)

### Sheet 3: Overall Metrics
- One row per metric
- All the key performance indicators

### Sheet 4: Per-Person Metrics
- One row per person (74 rows)
- Columns: person, precision, recall, f1_score, support
- Shows which people were recognized well vs poorly

### Sheet 5: Ground Truth
- Your original Excel data
- For reference

## 🎯 Understanding the Metrics

### Overall Accuracy
- **What**: Percentage of correct predictions
- **Formula**: (Correct Predictions) / (Total Ground Truth Entries)
- **Good**: > 90%
- **Excellent**: > 95%

### Detection Rate
- **What**: Percentage of ground truth entries that were detected (not missed)
- **Formula**: (Detected) / (Total Ground Truth Entries)
- **Good**: > 85%
- **Excellent**: > 95%

### Precision (Per Person)
- **What**: When model says "Person X", how often is it correct?
- **Formula**: (True Positives) / (True Positives + False Positives)
- **High precision**: Few false alarms

### Recall (Per Person)
- **What**: Out of all actual appearances of "Person X", how many were detected?
- **Formula**: (True Positives) / (True Positives + False Negatives)
- **High recall**: Few missed detections

### F1-Score
- **What**: Balance between precision and recall
- **Formula**: 2 × (Precision × Recall) / (Precision + Recall)
- **Best metric for overall performance**

## 📁 File Locations

After evaluation, all results are saved in:
```
backend/uploads/evaluation_<ID>/
├── eval_video_<filename>              # Original uploaded video
├── ground_truth_<filename>            # Original uploaded Excel
├── annotated_<filename>               # Video with predictions drawn
└── results/
    ├── evaluation_report.pdf          # Detailed PDF report
    ├── evaluation_report.xlsx         # Excel with 5 sheets
    ├── evaluation_report.json         # JSON data
    ├── confusion_matrix.png           # Confusion matrix image
    └── csv_exports/
        ├── confusion_matrix.csv
        ├── predictions.csv
        └── per_person_metrics.csv
```

## 🚀 API Endpoints (if you need programmatic access)

### POST `/api/evaluate`
**Upload video + Excel, run evaluation**
```bash
curl -X POST http://localhost:8000/api/evaluate \
  -F "video=@evaluation_video.mp4" \
  -F "ground_truth=@Arani_excel.xls" \
  -F "tolerance_seconds=2.0"
```

**Response**:
```json
{
  "success": true,
  "evaluation_id": "abc12345",
  "metrics": { ... },
  "reports": {
    "pdf": "/uploads/evaluation_abc12345/results/evaluation_report.pdf",
    "excel": "/uploads/evaluation_abc12345/results/evaluation_report.xlsx",
    "json": "/uploads/evaluation_abc12345/results/evaluation_report.json",
    "confusion_matrix_image": "/uploads/evaluation_abc12345/results/confusion_matrix.png",
    "annotated_video": "/uploads/evaluation_abc12345/annotated_video.mp4"
  }
}
```

### GET `/api/evaluate/{eval_id}/download/{report_type}`
**Download specific report**
```bash
# Download PDF
curl http://localhost:8000/api/evaluate/abc12345/download/pdf -o report.pdf

# Download Excel
curl http://localhost:8000/api/evaluate/abc12345/download/excel -o report.xlsx

# Download JSON
curl http://localhost:8000/api/evaluate/abc12345/download/json -o report.json
```

## ⚙️ Configuration

### Timestamp Tolerance
- **Default**: 2.0 seconds
- **Lower (0.5-1.0s)**: More strict matching, may increase missed detections
- **Higher (3.0-5.0s)**: More lenient matching, may match wrong frames

**Recommendation**: Start with 2.0s, adjust based on results

### Detection Speed
Already optimized for fast-moving people:
- Detection every 5-20 frames
- Adaptive based on scene motion
- Should catch people walking quickly

## 📈 Tips for Best Results

1. **Excel Format**:
   - Make sure timestamps are accurate (when person crosses exact boundary line)
   - Use format: `MM:SS` or seconds as decimal (e.g., `65.5` for 1:05.5)
   - Person names must EXACTLY match registered names (Person 1, Person 2, etc.)

2. **Video Quality**:
   - Better quality = better accuracy
   - Ensure boundary line is clearly visible
   - Consistent lighting helps

3. **Timestamp Matching**:
   - If many "missed" detections, increase tolerance to 3.0s
   - If wrong matches, decrease tolerance to 1.0s
   - Check "time_diff" column in Excel predictions sheet to see actual differences

4. **Understanding Confusion Matrix**:
   - Perfect recognition = only diagonal cells are colored
   - Off-diagonal = confusion (Person A predicted as Person B)
   - Look for patterns (does model confuse specific people?)

## 🐛 Troubleshooting

### "No face detected" errors during registration
- Check if image shows clear face
- Try a different photo with better lighting
- Face should be frontal, not side profile

### Evaluation takes too long
- Normal for 2-minute 74-person video: 3-5 minutes
- Check backend terminal for progress
- GPU would speed this up significantly

### Low accuracy
- Check if timestamps in Excel are accurate
- Verify person names match exactly
- Try adjusting tolerance
- Some people may be harder to recognize (similar faces)

### Missing predictions
- Increase timestamp tolerance
- Check if boundary line timing is precise
- Some people may be missed if they move very fast or are occluded

## 📞 Need Help?
Check the backend terminal for detailed logs during evaluation:
- `🎥 PROCESSING EVALUATION VIDEO` - Video processing started
- `⏱️  Progress: X/Y frames` - Processing progress
- `✅ Video processed: N predictions` - Extraction complete
- `📊 Step 1/2/3/4/5` - Evaluation pipeline stages
- `✅ EVALUATION COMPLETE!` - All done!

Any errors will be printed with full stack trace for debugging.
