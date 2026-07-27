"""
Evaluation Package
Tools for evaluating face recognition performance
"""

from .evaluator import FaceRecognitionEvaluator
from .video_processor import EvaluationVideoProcessor

__all__ = ['FaceRecognitionEvaluator', 'EvaluationVideoProcessor']
