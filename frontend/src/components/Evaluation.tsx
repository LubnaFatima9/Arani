import React, { useState, useMemo } from 'react';
import { Upload, FileText, Download, CheckCircle, AlertCircle, Loader, BarChart3, ChevronUp, ChevronDown } from 'lucide-react';

interface PerPersonMetric {
  person: string;
  precision: number;
  recall: number;
  f1_score: number;
  support: number;
}

interface EvaluationMetrics {
  overall_accuracy: number;
  detection_rate: number;
  average_confidence: number;
  precision_macro: number;
  recall_macro: number;
  f1_macro: number;
  precision_weighted: number;
  recall_weighted: number;
  f1_weighted: number;
  total_ground_truth_entries: number;
  total_detected: number;
  total_missed: number;
  match_quality_distribution: Record<string, number>;
  per_person_metrics: PerPersonMetric[];
}

interface EvaluationResult {
  success: boolean;
  evaluation_id: string;
  metrics: EvaluationMetrics;
  reports: {
    pdf: string;
    excel: string;
    json: string;
    confusion_matrix_image: string;
    annotated_video: string;
  };
  predictions_count: number;
  ground_truth_count: number;
}

type SortKey = keyof PerPersonMetric;
type SortDir = 'asc' | 'desc';

export default function Evaluation() {
  const [videoFile, setVideoFile] = useState<File | null>(null);
  const [excelFile, setExcelFile] = useState<File | null>(null);
  const [tolerance, setTolerance] = useState<number>(2.0);
  const [isProcessing, setIsProcessing] = useState(false);
  const [result, setResult] = useState<EvaluationResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [progress, setProgress] = useState<string>('');
  const [sortKey, setSortKey] = useState<SortKey>('person');
  const [sortDir, setSortDir] = useState<SortDir>('asc');
  const [personFilter, setPersonFilter] = useState('');

  const handleSort = (key: SortKey) => {
    if (sortKey === key) {
      setSortDir(d => d === 'asc' ? 'desc' : 'asc');
    } else {
      setSortKey(key);
      setSortDir(key === 'person' ? 'asc' : 'desc');
    }
  };

  const sortedPersonMetrics = useMemo(() => {
    if (!result?.metrics.per_person_metrics) return [];
    const filtered = result.metrics.per_person_metrics.filter(p =>
      p.person.toLowerCase().includes(personFilter.toLowerCase())
    );
    return [...filtered].sort((a, b) => {
      const av = a[sortKey];
      const bv = b[sortKey];
      const cmp = typeof av === 'string' ? av.localeCompare(bv as string) : (av as number) - (bv as number);
      return sortDir === 'asc' ? cmp : -cmp;
    });
  }, [result, sortKey, sortDir, personFilter]);

  const handleVideoUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setVideoFile(e.target.files[0]);
      setResult(null);
      setError(null);
    }
  };

  const handleExcelUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      setExcelFile(e.target.files[0]);
      setResult(null);
      setError(null);
    }
  };

  const handleEvaluate = async () => {
    if (!videoFile || !excelFile) {
      setError('Please upload both video and Excel ground truth files');
      return;
    }

    setIsProcessing(true);
    setError(null);
    setProgress('Uploading files...');

    try {
      const formData = new FormData();
      formData.append('video', videoFile);
      formData.append('ground_truth', excelFile);
      formData.append('tolerance_seconds', tolerance.toString());

      setProgress('Processing video...');
      const response = await fetch('http://localhost:8000/api/evaluate', {
        method: 'POST',
        body: formData,
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Evaluation failed');
      }

      const data: EvaluationResult = await response.json();
      setResult(data);
      setProgress('Evaluation complete!');
    } catch (err: any) {
      setError(err.message || 'An error occurred during evaluation');
    } finally {
      setIsProcessing(false);
    }
  };

  const downloadReport = (type: 'pdf' | 'excel' | 'json' | 'confusion_matrix') => {
    if (!result) return;
    const evalId = result.evaluation_id;
    const url = `http://localhost:8000/api/evaluate/${evalId}/download/${type}`;
    const a = document.createElement('a');
    a.href = url;
    a.download = type === 'confusion_matrix' ? 'confusion_matrix.png'
               : type === 'excel' ? 'evaluation_report.xlsx'
               : type === 'pdf'   ? 'evaluation_report.pdf'
               : 'evaluation_report.json';
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="bg-gradient-to-r from-purple-600 to-indigo-600 rounded-lg p-6 text-white">
        <h2 className="text-2xl font-bold mb-2 flex items-center gap-2">
          <BarChart3 className="w-8 h-8" />
          Model Evaluation
        </h2>
        <p className="text-purple-100">
          Evaluate face recognition performance with ground truth data. Generate confusion matrix, accuracy metrics, and detailed reports.
        </p>
      </div>

      {/* Upload Section */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Video Upload */}
        <div className="bg-white rounded-lg shadow-lg p-6">
          <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <Upload className="w-5 h-5 text-purple-600" />
            Upload Evaluation Video
          </h3>
          <label className="flex flex-col items-center justify-center w-full h-40 border-2 border-dashed border-gray-300 rounded-lg cursor-pointer hover:border-purple-500 transition-colors">
            <div className="flex flex-col items-center justify-center pt-5 pb-6 text-center px-4">
              {videoFile ? (
                <>
                  <CheckCircle className="w-10 h-10 mb-3 text-green-500" />
                  <p className="text-sm font-medium text-gray-700">{videoFile.name}</p>
                  <p className="text-xs text-gray-500 mt-1">{(videoFile.size / 1024 / 1024).toFixed(2)} MB</p>
                </>
              ) : (
                <>
                  <Upload className="w-10 h-10 mb-3 text-gray-400" />
                  <p className="mb-2 text-sm text-gray-500">
                    <span className="font-semibold">Click to upload</span> or drag and drop
                  </p>
                  <p className="text-xs text-gray-500">MP4, AVI, MOV (MAX. 500MB)</p>
                </>
              )}
            </div>
            <input
              type="file"
              className="hidden"
              accept="video/*"
              onChange={handleVideoUpload}
            />
          </label>
        </div>

        {/* Excel Upload */}
        <div className="bg-white rounded-lg shadow-lg p-6">
          <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <FileText className="w-5 h-5 text-green-600" />
            Upload Ground Truth (Excel)
          </h3>
          <label className="flex flex-col items-center justify-center w-full h-40 border-2 border-dashed border-gray-300 rounded-lg cursor-pointer hover:border-green-500 transition-colors">
            <div className="flex flex-col items-center justify-center pt-5 pb-6 text-center px-4">
              {excelFile ? (
                <>
                  <CheckCircle className="w-10 h-10 mb-3 text-green-500" />
                  <p className="text-sm font-medium text-gray-700">{excelFile.name}</p>
                  <p className="text-xs text-gray-500 mt-1">{(excelFile.size / 1024).toFixed(2)} KB</p>
                </>
              ) : (
                <>
                  <FileText className="w-10 h-10 mb-3 text-gray-400" />
                  <p className="mb-2 text-sm text-gray-500">
                    <span className="font-semibold">Click to upload</span> or drag and drop
                  </p>
                  <p className="text-xs text-gray-500">Excel file with Person & Timestamp columns</p>
                </>
              )}
            </div>
            <input
              type="file"
              className="hidden"
              accept=".xls,.xlsx"
              onChange={handleExcelUpload}
            />
          </label>
        </div>
      </div>

      {/* Settings */}
      <div className="bg-white rounded-lg shadow-lg p-6">
        <h3 className="text-lg font-semibold mb-4">Evaluation Settings</h3>
        <div className="flex items-center gap-4">
          <label className="text-sm font-medium text-gray-700">
            Timestamp Tolerance (seconds):
          </label>
          <input
            type="number"
            min="0.1"
            max="10"
            step="0.1"
            value={tolerance}
            onChange={(e) => setTolerance(parseFloat(e.target.value))}
            className="px-4 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-purple-500 focus:border-transparent"
          />
          <span className="text-sm text-gray-500">
            Maximum time difference to match predictions with ground truth
          </span>
        </div>
      </div>

      {/* Evaluate Button */}
      <button
        onClick={handleEvaluate}
        disabled={!videoFile || !excelFile || isProcessing}
        className="w-full bg-gradient-to-r from-purple-600 to-indigo-600 text-white px-6 py-4 rounded-lg font-semibold text-lg hover:from-purple-700 hover:to-indigo-700 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-3"
      >
        {isProcessing ? (
          <>
            <Loader className="w-6 h-6 animate-spin" />
            {progress}
          </>
        ) : (
          <>
            <BarChart3 className="w-6 h-6" />
            Run Evaluation
          </>
        )}
      </button>

      {/* Error */}
      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4 flex items-start gap-3">
          <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
          <div>
            <p className="text-red-800 font-medium">Error</p>
            <p className="text-red-700 text-sm">{error}</p>
          </div>
        </div>
      )}

      {/* Results */}
      {result && (
        <div className="space-y-6">
          {/* Metrics Grid */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <div className="bg-gradient-to-br from-green-500 to-green-600 rounded-lg p-4 text-white">
              <p className="text-sm opacity-90">Overall Accuracy</p>
              <p className="text-3xl font-bold">{(result.metrics.overall_accuracy * 100).toFixed(2)}%</p>
            </div>
            <div className="bg-gradient-to-br from-blue-500 to-blue-600 rounded-lg p-4 text-white">
              <p className="text-sm opacity-90">Detection Rate</p>
              <p className="text-3xl font-bold">{(result.metrics.detection_rate * 100).toFixed(2)}%</p>
            </div>
            <div className="bg-gradient-to-br from-purple-500 to-purple-600 rounded-lg p-4 text-white">
              <p className="text-sm opacity-90">F1-Score (Macro)</p>
              <p className="text-3xl font-bold">{result.metrics.f1_macro.toFixed(3)}</p>
            </div>
            <div className="bg-gradient-to-br from-orange-500 to-orange-600 rounded-lg p-4 text-white">
              <p className="text-sm opacity-90">Avg Confidence</p>
              <p className="text-3xl font-bold">{result.metrics.average_confidence.toFixed(3)}</p>
            </div>
          </div>

          {/* Detailed Metrics */}
          <div className="bg-white rounded-lg shadow-lg p-6">
            <h3 className="text-lg font-semibold mb-4">Detailed Metrics</h3>
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4 text-sm">
              <div>
                <p className="text-gray-600">Precision (Macro)</p>
                <p className="text-xl font-semibold">{result.metrics.precision_macro.toFixed(4)}</p>
              </div>
              <div>
                <p className="text-gray-600">Recall (Macro)</p>
                <p className="text-xl font-semibold">{result.metrics.recall_macro.toFixed(4)}</p>
              </div>
              <div>
                <p className="text-gray-600">Total Entries</p>
                <p className="text-xl font-semibold">{result.metrics.total_ground_truth_entries}</p>
              </div>
              <div>
                <p className="text-gray-600">Detected</p>
                <p className="text-xl font-semibold text-green-600">{result.metrics.total_detected}</p>
              </div>
              <div>
                <p className="text-gray-600">Missed</p>
                <p className="text-xl font-semibold text-red-600">{result.metrics.total_missed}</p>
              </div>
              <div>
                <p className="text-gray-600">Predictions</p>
                <p className="text-xl font-semibold">{result.predictions_count}</p>
              </div>
            </div>
          </div>

          {/* Confusion Matrix */}
          <div className="bg-white rounded-lg shadow-lg p-6">
            <h3 className="text-lg font-semibold mb-4">Confusion Matrix</h3>
            <img
              src={`http://localhost:8000${result.reports.confusion_matrix_image}`}
              alt="Confusion Matrix"
              className="w-full rounded-lg border border-gray-200"
            />
          </div>

          {/* Per-Person Metrics Table */}
          {result.metrics.per_person_metrics && result.metrics.per_person_metrics.length > 0 && (
            <div className="bg-white rounded-lg shadow-lg p-6">
              <h3 className="text-lg font-semibold mb-4">Per-Person Accuracy</h3>
              <p className="text-sm text-gray-500 mb-4">
                Click column headers to sort. Precision: how often the model was correct when it identified someone.
                Recall: how often the model correctly identified each person.
              </p>
              <input
                type="text"
                placeholder="Filter by person name..."
                value={personFilter}
                onChange={e => setPersonFilter(e.target.value)}
                className="mb-4 px-3 py-2 border border-gray-300 rounded-lg w-full max-w-xs focus:ring-2 focus:ring-purple-500 focus:border-transparent text-sm"
              />
              <div className="overflow-x-auto max-h-96 overflow-y-auto border border-gray-200 rounded-lg">
                <table className="w-full text-sm">
                  <thead className="bg-gray-50 sticky top-0 z-10">
                    <tr>
                      {(['person', 'precision', 'recall', 'f1_score', 'support'] as SortKey[]).map(col => (
                        <th
                          key={col}
                          onClick={() => handleSort(col)}
                          className="px-4 py-3 text-left font-semibold text-gray-700 cursor-pointer hover:bg-gray-100 select-none whitespace-nowrap"
                        >
                          <span className="flex items-center gap-1">
                            {col === 'f1_score' ? 'F1-Score' : col === 'support' ? 'GT Count' : col.charAt(0).toUpperCase() + col.slice(1)}
                            {sortKey === col ? (
                              sortDir === 'asc' ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />
                            ) : (
                              <span className="w-4 h-4 inline-block" />
                            )}
                          </span>
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {sortedPersonMetrics.map((p, i) => {
                      const f1Color = p.f1_score >= 0.8 ? 'text-green-700 font-semibold' :
                                      p.f1_score >= 0.5 ? 'text-yellow-700' : 'text-red-600';
                      return (
                        <tr key={p.person} className={i % 2 === 0 ? 'bg-white' : 'bg-gray-50'}>
                          <td className="px-4 py-2 font-medium text-gray-800">{p.person}</td>
                          <td className="px-4 py-2 text-gray-700">{(p.precision * 100).toFixed(1)}%</td>
                          <td className="px-4 py-2 text-gray-700">{(p.recall * 100).toFixed(1)}%</td>
                          <td className={`px-4 py-2 ${f1Color}`}>{p.f1_score.toFixed(3)}</td>
                          <td className="px-4 py-2 text-gray-500">{p.support}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
              <p className="text-xs text-gray-400 mt-2">Showing {sortedPersonMetrics.length} of {result.metrics.per_person_metrics.length} people</p>
            </div>
          )}

          {/* Download Reports */}
          <div className="bg-white rounded-lg shadow-lg p-6">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Download className="w-5 h-5 text-purple-600" />
              Download Reports
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <button
                onClick={() => downloadReport('excel')}
                className="flex items-center justify-center gap-2 bg-green-600 hover:bg-green-700 text-white px-6 py-3 rounded-lg font-medium transition-colors"
              >
                <Download className="w-5 h-5" />
                Excel Report (Timestamp Log + Metrics)
              </button>
              <button
                onClick={() => downloadReport('confusion_matrix')}
                className="flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 text-white px-6 py-3 rounded-lg font-medium transition-colors"
              >
                <Download className="w-5 h-5" />
                Confusion Matrix (PNG)
              </button>
              <button
                onClick={() => downloadReport('pdf')}
                className="flex items-center justify-center gap-2 bg-red-500 hover:bg-red-600 text-white px-6 py-3 rounded-lg font-medium transition-colors"
              >
                <Download className="w-5 h-5" />
                Full PDF Report
              </button>
              <button
                onClick={() => downloadReport('json')}
                className="flex items-center justify-center gap-2 bg-gray-500 hover:bg-gray-600 text-white px-6 py-3 rounded-lg font-medium transition-colors"
              >
                <Download className="w-5 h-5" />
                JSON Data
              </button>
            </div>
            <p className="mt-3 text-xs text-gray-500">
              The <strong>Excel report</strong> contains 6 sheets: <em>Timestamp Log</em> (colour-coded, submission-ready), Confusion Matrix, Per-Person Metrics, Overall Metrics, Raw Predictions, Ground Truth.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
