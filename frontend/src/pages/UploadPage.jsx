import { useState, useCallback } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { useDropzone } from 'react-dropzone';
import { uploadPdf, updateDifficulties, validateSchedule } from '../api';
import toast from 'react-hot-toast';
import { Upload, FileText, CheckCircle, AlertTriangle } from 'lucide-react';

const DIFFICULTIES = ['easy', 'medium', 'hard', 'very_hard'];
const DAY_NAMES = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'];

export default function UploadPage() {
  const { t } = useTranslation();
  const navigate = useNavigate();
  const [uploading, setUploading] = useState(false);
  const [schedule, setSchedule] = useState(null);
  const [difficulties, setDifficulties] = useState({});

  const onDrop = useCallback(async (acceptedFiles) => {
    const file = acceptedFiles[0];
    if (!file) return;
    setUploading(true);
    try {
      const res = await uploadPdf(file);
      setSchedule(res.data);
      // Initialize difficulties
      const diffs = {};
      res.data.courses.forEach((c) => {
        diffs[c.id] = c.difficulty || 'medium';
      });
      setDifficulties(diffs);
      toast.success(t('upload.success'));
    } catch (err) {
      toast.error(err.response?.data?.detail || t('upload.error'));
    } finally {
      setUploading(false);
    }
  }, [t]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    maxFiles: 1,
    maxSize: 10 * 1024 * 1024,
  });

  const handleDifficultyChange = (courseId, diff) => {
    setDifficulties((prev) => ({ ...prev, [courseId]: diff }));
  };

  const handleValidate = async () => {
    try {
      // Save difficulties
      const updates = Object.entries(difficulties).map(([course_id, difficulty]) => ({
        course_id,
        difficulty,
      }));
      await updateDifficulties(updates);
      await validateSchedule(schedule.id);
      toast.success('Emploi du temps validé !');
      navigate('/preferences');
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Erreur');
    }
  };

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <h1 className="text-2xl font-bold flex items-center gap-2">
        <Upload className="w-6 h-6 text-primary-600" />
        {t('upload.title')}
      </h1>

      {/* Dropzone */}
      {!schedule && (
        <div
          {...getRootProps()}
          className={`card border-2 border-dashed cursor-pointer text-center py-16 transition-colors
            ${isDragActive ? 'border-primary-500 bg-primary-50' : 'border-gray-300 hover:border-primary-400'}`}
        >
          <input {...getInputProps()} />
          {uploading ? (
            <div className="space-y-3">
              <div className="animate-spin w-8 h-8 border-4 border-primary-500 border-t-transparent rounded-full mx-auto" />
              <p className="text-gray-500">{t('upload.uploading')}</p>
            </div>
          ) : (
            <div className="space-y-3">
              <FileText className="w-12 h-12 text-gray-400 mx-auto" />
              <p className="text-gray-600 font-medium">{t('upload.dropzone')}</p>
              <p className="text-sm text-gray-400">{t('upload.maxSize')}</p>
            </div>
          )}
        </div>
      )}

      {/* Extracted courses */}
      {schedule && (
        <div className="space-y-6">
          <div className="card">
            <div className="flex items-center gap-2 mb-4">
              <CheckCircle className="w-5 h-5 text-green-500" />
              <h2 className="text-lg font-semibold">{t('upload.courses')} ({schedule.courses.length})</h2>
            </div>

            {schedule.courses.length === 0 && (
              <div className="flex items-center gap-2 p-4 bg-yellow-50 rounded-lg text-yellow-800">
                <AlertTriangle className="w-5 h-5" />
                <span>Aucun cours détecté. Vérifiez le format de votre PDF.</span>
              </div>
            )}

            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-gray-200">
                    <th className="text-left py-2 px-3 font-medium text-gray-500">Matière</th>
                    <th className="text-left py-2 px-3 font-medium text-gray-500">Jour</th>
                    <th className="text-left py-2 px-3 font-medium text-gray-500">Horaire</th>
                    <th className="text-left py-2 px-3 font-medium text-gray-500">{t('subjects.difficulty')}</th>
                  </tr>
                </thead>
                <tbody>
                  {schedule.courses.map((course) => (
                    <tr key={course.id} className="border-b border-gray-100 hover:bg-gray-50">
                      <td className="py-2 px-3 font-medium">{course.name}</td>
                      <td className="py-2 px-3">{DAY_NAMES[course.day_of_week]}</td>
                      <td className="py-2 px-3">{course.start_time} - {course.end_time}</td>
                      <td className="py-2 px-3">
                        <select
                          className="input-field text-sm py-1"
                          value={difficulties[course.id] || 'medium'}
                          onChange={(e) => handleDifficultyChange(course.id, e.target.value)}
                        >
                          {DIFFICULTIES.map((d) => (
                            <option key={d} value={d}>{t(`subjects.${d}`)}</option>
                          ))}
                        </select>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="flex justify-end">
            <button onClick={handleValidate} className="btn-primary">
              {t('upload.validate')}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
