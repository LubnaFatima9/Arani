"""
Evaluation Pipeline for Face Recognition System
Generates confusion matrix and accuracy metrics from ground truth and predictions
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
import cv2
from pathlib import Path
import json
from datetime import datetime
from sklearn.metrics import confusion_matrix, accuracy_score, precision_recall_fscore_support
import matplotlib.pyplot as plt
import seaborn as sns
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT
import os


class FaceRecognitionEvaluator:
    """Evaluates face recognition performance against ground truth"""
    
    def __init__(self, ground_truth_excel: str, num_people: int = 74):
        """
        Initialize evaluator
        
        Args:
            ground_truth_excel: Path to Excel file with ground truth (Person name, Timestamp columns)
            num_people: Number of unique people in the dataset
        """
        self.ground_truth_excel = ground_truth_excel
        self.num_people = num_people
        self.ground_truth_df = None
        self.predictions_df = None
        self.confusion_matrix_data = None
        self.metrics = {}
        
        # Load ground truth
        self.load_ground_truth()
    
    def load_ground_truth(self):
        """Load and parse ground truth from Excel file"""
        try:
            # Try different Excel engines based on file extension
            ext = os.path.splitext(self.ground_truth_excel)[1].lower()
            print(f"📂 Loading Excel file: {self.ground_truth_excel} (ext: {ext})")
            
            if ext == '.xls':
                self.ground_truth_df = pd.read_excel(self.ground_truth_excel, engine='xlrd', header=None)
            else:
                self.ground_truth_df = pd.read_excel(self.ground_truth_excel, engine='openpyxl', header=None)
            
            print(f"📊 Raw Excel shape: {self.ground_truth_df.shape}")
            print(f"📊 Raw Excel columns: {list(self.ground_truth_df.columns)}")
            print(f"📊 Raw Excel first 10 rows:\n{self.ground_truth_df.head(10)}")
            print(f"📊 Raw Excel dtypes:\n{self.ground_truth_df.dtypes}")
            
            # Assign column names by position (first = person, second = timestamp)
            col_names = list(self.ground_truth_df.columns)
            self.ground_truth_df = self.ground_truth_df.rename(columns={col_names[0]: 'person', col_names[1]: 'timestamp'})
            
            # Check if the true Excel header row is a labeling row (e.g. "Name", "Time") - skip it
            first_val = str(self.ground_truth_df.iloc[0]['person']).strip().lower()
            if first_val in ('name', 'person', 'subject', 'label', 'id'):
                self.ground_truth_df = self.ground_truth_df.iloc[1:].reset_index(drop=True)
                print("📊 Detected header row in data - skipped first row")
            
            # Drop completely empty rows
            self.ground_truth_df = self.ground_truth_df.dropna(how='all')
            print(f"📊 After dropping empty rows: {len(self.ground_truth_df)} rows")
            print(f"📊 Renamed columns: 0 → person, 1 → timestamp")
            
            # Convert timestamp to float (handle various formats)
            def parse_timestamp(ts):
                try:
                    if pd.isna(ts):
                        return None
                except (TypeError, ValueError):
                    pass
                if isinstance(ts, (int, float)):
                    return float(ts)
                if isinstance(ts, str):
                    ts = ts.strip()
                    if ':' in ts:
                        parts = ts.split(':')
                        try:
                            if len(parts) == 2:
                                return int(parts[0]) * 60 + float(parts[1])
                            elif len(parts) == 3:
                                return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
                        except ValueError:
                            pass
                    try:
                        return float(ts)
                    except ValueError:
                        pass
                # Handle pandas Timedelta or datetime objects
                try:
                    import datetime
                    if isinstance(ts, datetime.time):
                        total = ts.hour * 3600 + ts.minute * 60 + ts.second + ts.microsecond / 1e6
                        # Excel auto-formats plain numbers as time objects.
                        # e.g. user types "3" (3 seconds) → Excel stores as 00:03:00 → total = 180s
                        # e.g. user types "119" (119 seconds) → Excel stores as 01:59:00 → total = 7140s
                        # Recovery formula: if no sub-minute precision and total > video length (121s),
                        # the original value was ts.hour * 60 + ts.minute (treating h:mm as mm:ss mapping)
                        if ts.second == 0 and ts.microsecond == 0 and total > 121:
                            return float(ts.hour * 60 + ts.minute)  # e.g. 1:59 → 1*60+59 = 119s
                        return total
                    if isinstance(ts, datetime.timedelta):
                        secs = ts.total_seconds()
                        # Same fix: if timedelta is in whole minutes and exceeds video, use as seconds
                        if secs > 121 and secs % 60 == 0:
                            return secs / 60
                        return secs
                    if hasattr(ts, 'total_seconds'):
                        return ts.total_seconds()
                except Exception:
                    pass
                print(f"⚠️  Could not parse timestamp: {repr(ts)} (type: {type(ts).__name__})")
                return None
            
            print(f"\n📊 Raw timestamp values (first 10): {self.ground_truth_df['timestamp'].head(10).tolist()}")
            print(f"📊 Timestamp dtype: {self.ground_truth_df['timestamp'].dtype}")
            
            self.ground_truth_df['timestamp'] = self.ground_truth_df['timestamp'].apply(parse_timestamp)
            
            # Show parse results
            null_count = self.ground_truth_df['timestamp'].isna().sum()
            print(f"📊 After timestamp parsing: {len(self.ground_truth_df) - null_count} valid, {null_count} failed")
            
            # Remove rows with invalid timestamps
            self.ground_truth_df = self.ground_truth_df.dropna(subset=['timestamp'])
            
            # Convert person column to string and clean
            self.ground_truth_df['person'] = self.ground_truth_df['person'].astype(str).str.strip()
            
            # Sort by timestamp
            self.ground_truth_df = self.ground_truth_df.sort_values('timestamp').reset_index(drop=True)
            
            print(f"\n✅ Loaded ground truth: {len(self.ground_truth_df)} entries")
            if len(self.ground_truth_df) > 0:
                print(f"📊 People: {self.ground_truth_df['person'].nunique()} unique")
                print(f"⏱️  Time range: {self.ground_truth_df['timestamp'].min():.2f}s - {self.ground_truth_df['timestamp'].max():.2f}s")
                print(f"📊 Sample person values: {self.ground_truth_df['person'].head(5).tolist()}")
            else:
                raise ValueError("No valid rows found in Excel file after timestamp parsing!")
            
        except Exception as e:
            print(f"❌ Error loading ground truth: {e}")
            raise
    
    def match_predictions_to_ground_truth(self, predictions: List[Dict], tolerance_seconds: float = 2.0) -> pd.DataFrame:
        """
        Match predictions to ground truth entries based on timestamp proximity
        
        Args:
            predictions: List of predictions with format:
                [{
                    'timestamp': float,
                    'person': str,
                    'confidence': float,
                    'track_id': int
                }, ...]
            tolerance_seconds: Maximum time difference to consider a match
        
        Returns:
            DataFrame with matched predictions and ground truth
        """
        print(f"\n🔍 Matching {len(predictions)} predictions to {len(self.ground_truth_df)} ground truth entries")
        print(f"⏱️  Tolerance: ±{tolerance_seconds} seconds")
        
        if len(predictions) == 0:
            print("⚠️  WARNING: No predictions to match!")
        
        matches = []
        
        for idx, gt_row in self.ground_truth_df.iterrows():
            gt_person = gt_row['person']
            gt_timestamp = gt_row['timestamp']
            
            # Find all predictions within tolerance window
            candidates = [
                p for p in predictions
                if abs(p['timestamp'] - gt_timestamp) <= tolerance_seconds
            ]
            
            if len(candidates) == 0:
                # No detection at this timestamp
                matches.append({
                    'ground_truth': gt_person,
                    'predicted': 'Unknown',
                    'confidence': 0.0,
                    'gt_timestamp': gt_timestamp,
                    'pred_timestamp': None,
                    'time_diff': None,
                    'match_quality': 'missed'
                })
            else:
                # Find closest prediction by time
                closest = min(candidates, key=lambda p: abs(p['timestamp'] - gt_timestamp))
                
                time_diff = abs(closest['timestamp'] - gt_timestamp)
                match_quality = 'excellent' if time_diff < 0.5 else 'good' if time_diff < 1.0 else 'fair'
                
                matches.append({
                    'ground_truth': gt_person,
                    'predicted': closest['person'],
                    'confidence': closest['confidence'],
                    'gt_timestamp': gt_timestamp,
                    'pred_timestamp': closest['timestamp'],
                    'time_diff': time_diff,
                    'match_quality': match_quality,
                    'track_id': closest.get('track_id')
                })
        
        self.predictions_df = pd.DataFrame(matches)
        
        if len(self.predictions_df) == 0:
            print("❌ ERROR: No matches created! DataFrame is empty.")
        else:
            print(f"✅ Created {len(self.predictions_df)} matches")
            print(f"📊 DataFrame columns: {list(self.predictions_df.columns)}")
            print(f"📊 First few matches:\n{self.predictions_df.head()}")
        
        return self.predictions_df
    
    def generate_confusion_matrix(self) -> np.ndarray:
        """
        Generate confusion matrix from matched predictions
        
        Returns:
            Confusion matrix as numpy array (num_people+1 x num_people+1)
            Last row/col is "Unknown" category
        """
        if self.predictions_df is None:
            raise ValueError("No predictions matched yet. Run match_predictions_to_ground_truth() first.")
        
        # Get all unique person labels
        all_people = sorted(self.ground_truth_df['person'].unique())
        
        # Add "Unknown" category
        labels = all_people + ['Unknown']
        label_to_idx = {label: idx for idx, label in enumerate(labels)}
        
        # Initialize confusion matrix
        n = len(labels)
        cm = np.zeros((n, n), dtype=int)
        
        # Fill confusion matrix
        for _, row in self.predictions_df.iterrows():
            gt = row['ground_truth']
            pred = row['predicted']
            
            gt_idx = label_to_idx.get(gt, label_to_idx['Unknown'])
            pred_idx = label_to_idx.get(pred, label_to_idx['Unknown'])
            
            cm[gt_idx, pred_idx] += 1
        
        self.confusion_matrix_data = {
            'matrix': cm,
            'labels': labels
        }
        
        return cm
    
    def calculate_metrics(self) -> Dict:
        """
        Calculate comprehensive evaluation metrics
        
        Returns:
            Dictionary with accuracy, precision, recall, F1-score, etc.
        """
        if self.predictions_df is None or len(self.predictions_df) == 0:
            raise ValueError("No predictions matched yet. Run match_predictions_to_ground_truth() first.")
        
        print(f"\n📊 Calculating metrics from {len(self.predictions_df)} matches...")
        print(f"📊 DataFrame shape: {self.predictions_df.shape}")
        print(f"📊 DataFrame columns: {list(self.predictions_df.columns)}")
        
        # Verify required columns exist
        required_columns = ['ground_truth', 'predicted', 'confidence', 'match_quality']
        missing_columns = [col for col in required_columns if col not in self.predictions_df.columns]
        if missing_columns:
            raise ValueError(f"Missing required columns: {missing_columns}. Available columns: {list(self.predictions_df.columns)}")
        
        # Get labels - fill NaN predictions with 'Unknown' so sklearn sees uniform string types
        self.predictions_df['predicted'] = self.predictions_df['predicted'].fillna('Unknown').astype(str)
        y_true = self.predictions_df['ground_truth'].fillna('Unknown').astype(str).values
        y_pred = self.predictions_df['predicted'].values
        
        # Overall accuracy
        overall_accuracy = accuracy_score(y_true, y_pred)
        
        # Per-person metrics
        all_people = sorted(self.ground_truth_df['person'].unique())
        precision, recall, f1, support = precision_recall_fscore_support(
            y_true, y_pred, labels=all_people, average=None, zero_division=0
        )
        
        # Macro and weighted averages
        precision_macro, recall_macro, f1_macro, _ = precision_recall_fscore_support(
            y_true, y_pred, labels=all_people, average='macro', zero_division=0
        )
        precision_weighted, recall_weighted, f1_weighted, _ = precision_recall_fscore_support(
            y_true, y_pred, labels=all_people, average='weighted', zero_division=0
        )
        
        # Detection rate (percentage of ground truth entries that were detected)
        detected = self.predictions_df[self.predictions_df['predicted'] != 'Unknown']
        detection_rate = len(detected) / len(self.predictions_df)
        
        # Average confidence
        avg_confidence = self.predictions_df[self.predictions_df['confidence'] > 0]['confidence'].mean()
        
        # Match quality distribution
        quality_dist = self.predictions_df['match_quality'].value_counts().to_dict()
        
        # Per-person metrics
        per_person_metrics = []
        for i, person in enumerate(all_people):
            per_person_metrics.append({
                'person': person,
                'precision': float(precision[i]),
                'recall': float(recall[i]),
                'f1_score': float(f1[i]),
                'support': int(support[i])
            })
        
        def safe_float(v):
            """Convert to float, replacing nan/inf with 0.0 for JSON safety"""
            try:
                f = float(v)
                if f != f or f == float('inf') or f == float('-inf'):  # nan or inf check
                    return 0.0
                return f
            except (TypeError, ValueError):
                return 0.0
        
        self.metrics = {
            'overall_accuracy': safe_float(overall_accuracy),
            'detection_rate': safe_float(detection_rate),
            'average_confidence': safe_float(avg_confidence),
            'precision_macro': safe_float(precision_macro),
            'recall_macro': safe_float(recall_macro),
            'f1_macro': safe_float(f1_macro),
            'precision_weighted': safe_float(precision_weighted),
            'recall_weighted': safe_float(recall_weighted),
            'f1_weighted': safe_float(f1_weighted),
            'match_quality_distribution': quality_dist,
            'per_person_metrics': [{k: safe_float(v) if isinstance(v, float) else v for k, v in p.items()} for p in per_person_metrics],
            'total_ground_truth_entries': len(self.predictions_df),
            'total_detected': len(detected),
            'total_missed': len(self.predictions_df) - len(detected)
        }
        
        return self.metrics
    
    def visualize_confusion_matrix(self, output_path: str, figsize: Tuple[int, int] = (16, 14)):
        """
        Generate confusion matrix heatmap visualization
        
        Args:
            output_path: Path to save the image
            figsize: Figure size (width, height)
        """
        if self.confusion_matrix_data is None:
            raise ValueError("Generate confusion matrix first using generate_confusion_matrix()")
        
        cm = self.confusion_matrix_data['matrix']
        labels = self.confusion_matrix_data['labels']
        
        # Create figure
        plt.figure(figsize=figsize)
        
        # Create heatmap
        sns.heatmap(
            cm,
            annot=True,
            fmt='d',
            cmap='Blues',
            xticklabels=labels,
            yticklabels=labels,
            cbar_kws={'label': 'Number of Predictions'},
            square=True,
            linewidths=0.5,
            linecolor='gray'
        )
        
        plt.title('Face Recognition Confusion Matrix', fontsize=16, fontweight='bold', pad=20)
        plt.xlabel('Predicted Person', fontsize=12, fontweight='bold')
        plt.ylabel('Ground Truth Person', fontsize=12, fontweight='bold')
        plt.xticks(rotation=90, ha='right')
        plt.yticks(rotation=0)
        plt.tight_layout()
        
        # Save
        plt.savefig(output_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"✅ Confusion matrix visualization saved: {output_path}")
    
    @staticmethod
    def _secs_to_mmss(seconds) -> str:
        """Convert a float seconds value to MM:SS string for readability."""
        try:
            s = float(seconds)
            m = int(s) // 60
            sec = int(s) % 60
            return f"{m:02d}:{sec:02d}"
        except (TypeError, ValueError):
            return ""

    def export_to_excel(self, output_path: str):
        """
        Export evaluation results to Excel with multiple sheets.
        Sheet 1  – Timestamp Log   (clean, submission-ready)
        Sheet 2  – Confusion Matrix
        Sheet 3  – Per-Person Metrics
        Sheet 4  – Overall Metrics
        Sheet 5  – Raw Predictions  (full detail)
        Sheet 6  – Ground Truth
        """
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        from openpyxl.utils import get_column_letter

        with pd.ExcelWriter(output_path, engine='openpyxl') as writer:

            # ── Sheet 1: Timestamp Log (clean, submission-ready) ─────────────
            if self.predictions_df is not None:
                ts_df = self.predictions_df.copy()

                # Human-readable timestamps
                ts_df['Ground Truth Person'] = ts_df['ground_truth']
                ts_df['Timestamp (MM:SS)'] = ts_df['gt_timestamp'].apply(self._secs_to_mmss)
                ts_df['Timestamp (s)'] = ts_df['gt_timestamp'].round(2)
                ts_df['Predicted Person'] = ts_df['predicted']
                ts_df['Correct?'] = ts_df.apply(
                    lambda r: 'YES' if r['ground_truth'] == r['predicted'] else 'NO', axis=1
                )
                ts_df['Confidence'] = ts_df['confidence'].round(4)
                ts_df['Match Quality'] = ts_df['match_quality']

                log_df = ts_df[['Ground Truth Person', 'Timestamp (MM:SS)', 'Timestamp (s)',
                                 'Predicted Person', 'Correct?', 'Confidence', 'Match Quality']]
                log_df.to_excel(writer, sheet_name='Timestamp Log', index=False)

                # Style the Timestamp Log sheet
                ws = writer.sheets['Timestamp Log']
                header_fill = PatternFill(start_color='4472C4', end_color='4472C4', fill_type='solid')
                yes_fill = PatternFill(start_color='C6EFCE', end_color='C6EFCE', fill_type='solid')
                no_fill  = PatternFill(start_color='FFC7CE', end_color='FFC7CE', fill_type='solid')
                bold = Font(bold=True, color='FFFFFF')
                thin = Border(
                    left=Side(style='thin'), right=Side(style='thin'),
                    top=Side(style='thin'), bottom=Side(style='thin'))

                for col_idx, col in enumerate(log_df.columns, 1):
                    cell = ws.cell(row=1, column=col_idx)
                    cell.font = bold
                    cell.fill = header_fill
                    cell.alignment = Alignment(horizontal='center')
                    ws.column_dimensions[get_column_letter(col_idx)].width = max(len(col) + 4, 16)

                correct_col = log_df.columns.tolist().index('Correct?') + 1
                for row_idx in range(2, ws.max_row + 1):
                    correct_cell = ws.cell(row=row_idx, column=correct_col)
                    for c in range(1, len(log_df.columns) + 1):
                        ws.cell(row=row_idx, column=c).border = thin
                    if correct_cell.value == 'YES':
                        correct_cell.fill = yes_fill
                        correct_cell.font = Font(bold=True, color='276221')
                    elif correct_cell.value == 'NO':
                        correct_cell.fill = no_fill
                        correct_cell.font = Font(bold=True, color='9C0007')

            # ── Sheet 2: Confusion Matrix ────────────────────────────────────
            if self.confusion_matrix_data:
                cm = self.confusion_matrix_data['matrix']
                labels = self.confusion_matrix_data['labels']
                cm_df = pd.DataFrame(cm, index=labels, columns=labels)
                cm_df.to_excel(writer, sheet_name='Confusion Matrix')

                ws = writer.sheets['Confusion Matrix']
                # Bold header row and index column
                header_fill2 = PatternFill(start_color='2E75B6', end_color='2E75B6', fill_type='solid')
                for cell in ws[1]:
                    cell.font = Font(bold=True, color='FFFFFF')
                    cell.fill = header_fill2
                for row in ws.iter_rows(min_row=2, max_col=1):
                    for cell in row:
                        cell.font = Font(bold=True, color='FFFFFF')
                        cell.fill = header_fill2

            # ── Sheet 3: Per-Person Metrics ──────────────────────────────────
            if self.metrics and 'per_person_metrics' in self.metrics:
                per_person_df = pd.DataFrame(self.metrics['per_person_metrics'])
                # Rename for clarity
                per_person_df = per_person_df.rename(columns={
                    'person': 'Person',
                    'precision': 'Precision',
                    'recall': 'Recall',
                    'f1_score': 'F1-Score',
                    'support': 'GT Count'
                })
                per_person_df = per_person_df.sort_values('F1-Score', ascending=False).reset_index(drop=True)
                per_person_df[['Precision', 'Recall', 'F1-Score']] = \
                    per_person_df[['Precision', 'Recall', 'F1-Score']].round(4)
                per_person_df.to_excel(writer, sheet_name='Per-Person Metrics', index=False)

                ws = writer.sheets['Per-Person Metrics']
                header_fill3 = PatternFill(start_color='375623', end_color='375623', fill_type='solid')
                for cell in ws[1]:
                    cell.font = Font(bold=True, color='FFFFFF')
                    cell.fill = header_fill3
                    cell.alignment = Alignment(horizontal='center')

            # ── Sheet 4: Overall Metrics ─────────────────────────────────────
            if self.metrics:
                readable_keys = {
                    'overall_accuracy': 'Overall Accuracy',
                    'detection_rate': 'Detection Rate',
                    'average_confidence': 'Average Confidence',
                    'precision_macro': 'Precision (Macro)',
                    'recall_macro': 'Recall (Macro)',
                    'f1_macro': 'F1-Score (Macro)',
                    'precision_weighted': 'Precision (Weighted)',
                    'recall_weighted': 'Recall (Weighted)',
                    'f1_weighted': 'F1-Score (Weighted)',
                    'total_ground_truth_entries': 'Total GT Entries',
                    'total_detected': 'Total Detected',
                    'total_missed': 'Total Missed',
                }
                pct_keys = {'overall_accuracy', 'detection_rate'}
                metrics_data = []
                for key, label in readable_keys.items():
                    val = self.metrics.get(key, '')
                    if key in pct_keys and isinstance(val, float):
                        display = f"{val * 100:.2f}%"
                    elif isinstance(val, float):
                        display = f"{val:.4f}"
                    else:
                        display = str(val)
                    metrics_data.append({'Metric': label, 'Value': display})
                metrics_df = pd.DataFrame(metrics_data)
                metrics_df.to_excel(writer, sheet_name='Overall Metrics', index=False)

                ws = writer.sheets['Overall Metrics']
                for cell in ws[1]:
                    cell.font = Font(bold=True, color='FFFFFF')
                    cell.fill = PatternFill(start_color='7030A0', end_color='7030A0', fill_type='solid')
                ws.column_dimensions['A'].width = 30
                ws.column_dimensions['B'].width = 20

            # ── Sheet 5: Raw Predictions ─────────────────────────────────────
            if self.predictions_df is not None:
                self.predictions_df.to_excel(writer, sheet_name='Raw Predictions', index=False)

            # ── Sheet 6: Ground Truth ────────────────────────────────────────
            if self.ground_truth_df is not None:
                self.ground_truth_df.to_excel(writer, sheet_name='Ground Truth', index=False)

        print(f"✅ Excel report saved: {output_path}")
    
    def export_to_json(self, output_path: str):
        """Export evaluation results to JSON"""
        data = {
            'evaluation_date': datetime.now().isoformat(),
            'ground_truth_file': self.ground_truth_excel,
            'num_people': self.num_people,
            'confusion_matrix': self.confusion_matrix_data['matrix'].tolist() if self.confusion_matrix_data else None,
            'labels': self.confusion_matrix_data['labels'] if self.confusion_matrix_data else None,
            'metrics': self.metrics,
            'predictions': self.predictions_df.to_dict('records') if self.predictions_df is not None else []
        }
        
        with open(output_path, 'w') as f:
            json.dump(data, f, indent=2)
        
        print(f"✅ JSON report saved: {output_path}")
    
    def export_to_csv(self, output_dir: str):
        """Export evaluation results to CSV files"""
        os.makedirs(output_dir, exist_ok=True)
        
        # Confusion matrix
        if self.confusion_matrix_data:
            cm = self.confusion_matrix_data['matrix']
            labels = self.confusion_matrix_data['labels']
            cm_df = pd.DataFrame(cm, index=labels, columns=labels)
            cm_df.to_csv(os.path.join(output_dir, 'confusion_matrix.csv'))
        
        # Predictions
        if self.predictions_df is not None:
            self.predictions_df.to_csv(os.path.join(output_dir, 'predictions.csv'), index=False)
        
        # Metrics
        if self.metrics and 'per_person_metrics' in self.metrics:
            per_person_df = pd.DataFrame(self.metrics['per_person_metrics'])
            per_person_df.to_csv(os.path.join(output_dir, 'per_person_metrics.csv'), index=False)
        
        print(f"✅ CSV reports saved in: {output_dir}")
    
    def generate_pdf_report(self, output_path: str, confusion_matrix_image: str):
        """
        Generate comprehensive PDF evaluation report
        
        Args:
            output_path: Path to save PDF
            confusion_matrix_image: Path to confusion matrix image
        """
        doc = SimpleDocTemplate(output_path, pagesize=A4)
        story = []
        styles = getSampleStyleSheet()
        
        # Custom styles
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=24,
            textColor=colors.HexColor('#1a1a1a'),
            spaceAfter=30,
            alignment=TA_CENTER,
            fontName='Helvetica-Bold'
        )
        
        heading_style = ParagraphStyle(
            'CustomHeading',
            parent=styles['Heading2'],
            fontSize=16,
            textColor=colors.HexColor('#2c3e50'),
            spaceAfter=12,
            spaceBefore=12,
            fontName='Helvetica-Bold'
        )
        
        # Title
        story.append(Paragraph("Face Recognition Evaluation Report", title_style))
        story.append(Spacer(1, 0.2*inch))
        
        # Metadata
        metadata = [
            ["Evaluation Date:", datetime.now().strftime("%Y-%m-%d %H:%M:%S")],
            ["Ground Truth File:", os.path.basename(self.ground_truth_excel)],
            ["Number of People:", str(self.num_people)],
            ["Total Entries:", str(len(self.predictions_df)) if self.predictions_df is not None else "N/A"]
        ]
        
        metadata_table = Table(metadata, colWidths=[2.5*inch, 4*inch])
        metadata_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 10),
            ('FONTNAME', (0, 0), (0, -1), 'Helvetica-Bold'),
            ('TEXTCOLOR', (0, 0), (0, -1), colors.HexColor('#2c3e50')),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
            ('ROWBACKGROUNDS', (0, 0), (-1, -1), [colors.white, colors.HexColor('#f7f9fc')])
        ]))
        story.append(metadata_table)
        story.append(Spacer(1, 0.3*inch))
        
        # Overall Metrics
        if self.metrics:
            story.append(Paragraph("Overall Performance Metrics", heading_style))
            
            metrics_data = [
                ["Metric", "Value"],
                ["Overall Accuracy", f"{self.metrics['overall_accuracy']*100:.2f}%"],
                ["Detection Rate", f"{self.metrics['detection_rate']*100:.2f}%"],
                ["Average Confidence", f"{self.metrics['average_confidence']:.4f}"],
                ["Precision (Macro)", f"{self.metrics['precision_macro']:.4f}"],
                ["Recall (Macro)", f"{self.metrics['recall_macro']:.4f}"],
                ["F1-Score (Macro)", f"{self.metrics['f1_macro']:.4f}"],
                ["Precision (Weighted)", f"{self.metrics['precision_weighted']:.4f}"],
                ["Recall (Weighted)", f"{self.metrics['recall_weighted']:.4f}"],
                ["F1-Score (Weighted)", f"{self.metrics['f1_weighted']:.4f}"],
                ["Total Detected", str(self.metrics['total_detected'])],
                ["Total Missed", str(self.metrics['total_missed'])]
            ]
            
            metrics_table = Table(metrics_data, colWidths=[3.5*inch, 2.5*inch])
            metrics_table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 10),
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#3498db')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('ALIGN', (1, 1), (1, -1), 'RIGHT'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f7f9fc')])
            ]))
            story.append(metrics_table)
            story.append(Spacer(1, 0.3*inch))
        
        # Page break before confusion matrix
        story.append(PageBreak())
        
        # Confusion Matrix
        story.append(Paragraph("Confusion Matrix", heading_style))
        story.append(Spacer(1, 0.1*inch))
        
        if os.path.exists(confusion_matrix_image):
            img = Image(confusion_matrix_image, width=7*inch, height=6*inch)
            story.append(img)
        else:
            story.append(Paragraph("Confusion matrix image not found.", styles['Normal']))
        
        story.append(PageBreak())
        
        # Per-Person Metrics (if available and not too many)
        if self.metrics and 'per_person_metrics' in self.metrics:
            story.append(Paragraph("Per-Person Performance", heading_style))
            
            per_person = self.metrics['per_person_metrics']
            
            # Show top 20 and bottom 20
            per_person_sorted = sorted(per_person, key=lambda x: x['f1_score'], reverse=True)
            
            # Top performers
            story.append(Paragraph("Top Performers (by F1-Score)", styles['Heading3']))
            top_data = [["Person", "Precision", "Recall", "F1-Score", "Support"]]
            for p in per_person_sorted[:20]:
                top_data.append([
                    p['person'],
                    f"{p['precision']:.3f}",
                    f"{p['recall']:.3f}",
                    f"{p['f1_score']:.3f}",
                    str(p['support'])
                ])
            
            top_table = Table(top_data, colWidths=[2*inch, 1*inch, 1*inch, 1*inch, 1*inch])
            top_table.setStyle(TableStyle([
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 8),
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#27ae60')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f7f9fc')])
            ]))
            story.append(top_table)
            story.append(Spacer(1, 0.2*inch))
        
        # Build PDF
        doc.build(story)
        print(f"✅ PDF report saved: {output_path}")
    
    def run_full_evaluation(self, predictions: List[Dict], output_dir: str, tolerance_seconds: float = 2.0):
        """
        Run complete evaluation pipeline
        
        Args:
            predictions: List of predictions from video processing
            output_dir: Directory to save all outputs
            tolerance_seconds: Timestamp matching tolerance
        """
        os.makedirs(output_dir, exist_ok=True)
        
        print("\n" + "="*60)
        print("🎯 FACE RECOGNITION EVALUATION")
        print("="*60 + "\n")
        
        # Step 1: Match predictions
        print("📊 Step 1: Matching predictions to ground truth...")
        self.match_predictions_to_ground_truth(predictions, tolerance_seconds)
        
        # Step 2: Generate confusion matrix
        print("📊 Step 2: Generating confusion matrix...")
        self.generate_confusion_matrix()
        
        # Step 3: Calculate metrics
        print("📊 Step 3: Calculating metrics...")
        self.calculate_metrics()
        
        # Step 4: Visualize confusion matrix
        print("📊 Step 4: Creating visualizations...")
        cm_image_path = os.path.join(output_dir, 'confusion_matrix.png')
        self.visualize_confusion_matrix(cm_image_path)
        
        # Step 5: Export results
        print("📊 Step 5: Exporting results...")
        self.export_to_excel(os.path.join(output_dir, 'evaluation_report.xlsx'))
        self.export_to_json(os.path.join(output_dir, 'evaluation_report.json'))
        self.export_to_csv(os.path.join(output_dir, 'csv_exports'))
        self.generate_pdf_report(
            os.path.join(output_dir, 'evaluation_report.pdf'),
            cm_image_path
        )
        
        print("\n" + "="*60)
        print("✅ EVALUATION COMPLETE!")
        print("="*60)
        print(f"\n📁 All reports saved in: {output_dir}")
        print(f"\n🎯 Overall Accuracy: {self.metrics['overall_accuracy']*100:.2f}%")
        print(f"🔍 Detection Rate: {self.metrics['detection_rate']*100:.2f}%")
        print(f"📈 F1-Score (Macro): {self.metrics['f1_macro']:.4f}")
        
        return self.metrics
