import { useState, useEffect, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { useParams, useNavigate } from 'react-router-dom';
import FullCalendar from '@fullcalendar/react';
import dayGridPlugin from '@fullcalendar/daygrid';
import timeGridPlugin from '@fullcalendar/timegrid';
import { getPlans, getPlan, exportPdf, exportExcel } from '../api';
import toast from 'react-hot-toast';
import { Calendar, FileDown, FileSpreadsheet, Clock, BookOpen, AlertCircle, CheckCircle } from 'lucide-react';

const SLOT_COLORS = {
  study: { bg: '#3B82F6', border: '#1E40AF', name: 'Étude' },
  review: { bg: '#F59E0B', border: '#B45309', name: 'Révision' },
  break: { bg: '#10B981', border: '#047857', name: 'Pause' },
};

const DIFFICULTY_LEVELS = {
  easy: { color: '#10B981', label: '●', title: 'Facile' },
  medium: { color: '#F59E0B', label: '●●', title: 'Moyen' },
  hard: { color: '#EF4444', label: '●●●', title: 'Difficile' },
  very_hard: { color: '#991B1B', label: '●●●●', title: 'Très difficile' },
};

function getRefDate(dayOfWeek) {
  const baseMonday = new Date(2026, 2, 30);
  const d = new Date(baseMonday);
  d.setDate(d.getDate() + dayOfWeek);
  return d;
}

function timeToMinutes(time) {
  const [h, m] = time.split(':').map(Number);
  return h * 60 + m;
}

export default function CalendarPage() {
  const { t } = useTranslation();
  const { planId } = useParams();
  const navigate = useNavigate();
  const [plans, setPlans] = useState([]);
  const [activePlan, setActivePlan] = useState(null);
  const [loading, setLoading] = useState(true);
  const [calendarView, setCalendarView] = useState('timeGridWeek');
  const [expandedSubject, setExpandedSubject] = useState(null);

  useEffect(() => {
    if (planId) {
      getPlan(planId)
        .then((res) => setActivePlan(res.data))
        .catch(() => toast.error('Plan not found'))
        .finally(() => setLoading(false));
    } else {
      getPlans()
        .then((res) => {
          setPlans(res.data);
          if (res.data.length > 0) setActivePlan(res.data[0]);
        })
        .finally(() => setLoading(false));
    }
  }, [planId]);

  const stats = useMemo(() => {
    if (!activePlan?.plan_data) return null;
    const slots = activePlan.plan_data;
    const byType = { study: 0, review: 0, break: 0 };
    const bySubject = {};
    const byDifficulty = { easy: 0, medium: 0, hard: 0, very_hard: 0 };
    
    slots.forEach((slot) => {
      byType[slot.slot_type] = (byType[slot.slot_type] || 0) + 1;
      bySubject[slot.subject] = (bySubject[slot.subject] || 0) + (timeToMinutes(slot.end_time) - timeToMinutes(slot.start_time));
      if (slot.slot_type === 'study' || slot.slot_type === 'review') {
        byDifficulty[slot.difficulty] = (byDifficulty[slot.difficulty] || 0) + (timeToMinutes(slot.end_time) - timeToMinutes(slot.start_time));
      }
    });
    
    const totalStudyMinutes = Object.entries(bySubject).reduce((sum, [_, mins]) => sum + mins, 0);
    const uniqueSubjects = Object.keys(bySubject).length;
    
    return { byType, bySubject, byDifficulty, totalStudyMinutes, uniqueSubjects, slots };
  }, [activePlan]);

  const events = useMemo(() => {
    if (!activePlan?.plan_data) return [];
    return activePlan.plan_data.map((slot, i) => {
      const date = getRefDate(slot.day_of_week);
      const dateStr = date.toISOString().split('T')[0];
      const colors = SLOT_COLORS[slot.slot_type] || SLOT_COLORS.study;
      const diff = DIFFICULTY_LEVELS[slot.difficulty] || DIFFICULTY_LEVELS.medium;
      return {
        id: String(i),
        title: slot.subject,
        start: `${dateStr}T${slot.start_time}:00`,
        end: `${dateStr}T${slot.end_time}:00`,
        backgroundColor: colors.bg,
        borderColor: colors.border,
        textColor: '#ffffff',
        extendedProps: { slot_type: slot.slot_type, difficulty: slot.difficulty, diffColor: diff.color, slotIndex: i },
      };
    });
  }, [activePlan]);

  const handleExportPdf = async () => {
    if (!activePlan) return;
    try {
      const res = await exportPdf(activePlan.id);
      const url = URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a');
      a.href = url;
      a.download = `${activePlan.name}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success('PDF téléchargé');
    } catch {
      toast.error('Erreur export');
    }
  };

  const handleExportExcel = async () => {
    if (!activePlan) return;
    try {
      const res = await exportExcel(activePlan.id);
      const url = URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a');
      a.href = url;
      a.download = `${activePlan.name}.xlsx`;
      a.click();
      URL.revokeObjectURL(url);
      toast.success('Excel téléchargé');
    } catch {
      toast.error('Erreur export');
    }
  };

  if (loading) return <div className="text-center py-16 text-gray-400">Chargement...</div>;

  if (!activePlan) {
    return (
      <div className="text-center py-16">
        <Calendar className="w-12 h-12 text-gray-300 mx-auto mb-4" />
        <p className="text-gray-500">{t('calendar.noPlans')}</p>
        <button onClick={() => navigate('/generate')} className="btn-primary mt-4">
          Générer un plan
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col gap-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold flex items-center gap-2">
              <Calendar className="w-8 h-8 text-primary-600" />
              {activePlan.name}
            </h1>
            <p className="text-gray-500 text-sm mt-1">Variante {activePlan.variant} • {activePlan.plan_data?.length || 0} sessions</p>
          </div>

          <div className="flex flex-wrap gap-2 sm:gap-3">
            {plans.length > 1 && (
              <select
                className="input-field text-sm"
                value={activePlan.id}
                onChange={(e) => {
                  const p = plans.find((pl) => pl.id === e.target.value);
                  if (p) setActivePlan(p);
                }}
              >
                {plans.map((p) => (
                  <option key={p.id} value={p.id}>{p.name}</option>
                ))}
              </select>
            )}
            <button onClick={handleExportPdf} className="btn-secondary text-sm flex items-center gap-1 whitespace-nowrap">
              <FileDown className="w-4 h-4" /> PDF
            </button>
            <button onClick={handleExportExcel} className="btn-secondary text-sm flex items-center gap-1 whitespace-nowrap">
              <FileSpreadsheet className="w-4 h-4" /> Excel
            </button>
          </div>
        </div>

        {/* Stats Cards */}
        {stats && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
            <div className="card p-4 bg-gradient-to-br from-blue-50 to-blue-100 border border-blue-200">
              <div className="text-xs font-semibold text-blue-900 mb-1">Étude totale</div>
              <div className="text-2xl font-bold text-blue-700">{Math.round(stats.totalStudyMinutes / 60)}h</div>
              <div className="text-xs text-blue-600 mt-1">{stats.totalStudyMinutes} min</div>
            </div>
            <div className="card p-4 bg-gradient-to-br from-purple-50 to-purple-100 border border-purple-200">
              <div className="text-xs font-semibold text-purple-900 mb-1">Sujets</div>
              <div className="text-2xl font-bold text-purple-700">{stats.uniqueSubjects}</div>
              <div className="text-xs text-purple-600 mt-1">à étudier</div>
            </div>
            <div className="card p-4 bg-gradient-to-br from-orange-50 to-orange-100 border border-orange-200">
              <div className="text-xs font-semibold text-orange-900 mb-1">Sessions</div>
              <div className="text-2xl font-bold text-orange-700">{stats.byType.study + stats.byType.review}</div>
              <div className="text-xs text-orange-600 mt-1">{stats.byType.break} pauses</div>
            </div>
            <div className="card p-4 bg-gradient-to-br from-green-50 to-green-100 border border-green-200">
              <div className="text-xs font-semibold text-green-900 mb-1">Jours</div>
              <div className="text-2xl font-bold text-green-700">{new Set(stats.slots.map(s => s.day_of_week)).size}</div>
              <div className="text-xs text-green-600 mt-1">jours de cours</div>
            </div>
          </div>
        )}
      </div>

      {/* Legend & Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex flex-wrap gap-4 text-sm">
          {Object.entries(SLOT_COLORS).map(([type, config]) => (
            <div key={type} className="flex items-center gap-2">
              <div className="w-4 h-4 rounded" style={{ backgroundColor: config.bg, borderLeft: `3px solid ${config.border}` }} />
              <span className="font-medium">{config.name}</span>
            </div>
          ))}
        </div>

        <div className="flex gap-2">
          <button
            onClick={() => setCalendarView('timeGridWeek')}
            className={`px-3 py-1 rounded text-sm font-medium transition-colors ${
              calendarView === 'timeGridWeek' ? 'bg-primary-600 text-white' : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
            }`}
          >
            Semaine
          </button>
          <button
            onClick={() => setCalendarView('dayGridMonth')}
            className={`px-3 py-1 rounded text-sm font-medium transition-colors ${
              calendarView === 'dayGridMonth' ? 'bg-primary-600 text-white' : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
            }`}
          >
            Mois
          </button>
          <button
            onClick={() => setCalendarView('timeGridDay')}
            className={`px-3 py-1 rounded text-sm font-medium transition-colors ${
              calendarView === 'timeGridDay' ? 'bg-primary-600 text-white' : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
            }`}
          >
            Jour
          </button>
        </div>
      </div>

      {/* Calendar */}
      <div className="card p-4 bg-white">
        <FullCalendar
          plugins={[dayGridPlugin, timeGridPlugin]}
          initialView={calendarView}
          view={calendarView}
          onViewDidMount={(info) => setCalendarView(info.view.type)}
          initialDate="2026-03-30"
          headerToolbar={{
            left: 'prev,next today',
            center: 'title',
            right: '',
          }}
          events={events}
          locale="fr"
          allDaySlot={false}
          slotMinTime="06:00:00"
          slotMaxTime="24:00:00"
          height="auto"
          weekends={true}
          nowIndicator={false}
          dayHeaderFormat={{ weekday: 'long', month: 'numeric', day: 'numeric' }}
          slotLabelFormat={{ hour: '2-digit', minute: '2-digit', hour12: false }}
          eventContent={(info) => {
            const diff = DIFFICULTY_LEVELS[info.event.extendedProps.difficulty];
            return (
              <div className="p-1 text-xs leading-tight w-full">
                <div className="font-semibold truncate">{info.event.title}</div>
                <div className="opacity-75 text-xs">{info.timeText}</div>
                {info.event.extendedProps.slot_type !== 'break' && (
                  <div className="text-xs mt-0.5" style={{ color: diff.color }}>
                    {diff.label}
                  </div>
                )}
              </div>
            );
          }}
          eventClassNames={() => 'cursor-pointer hover:shadow-lg transition-all'}
        />
      </div>

      {/* Subjects breakdown */}
      {stats && Object.keys(stats.bySubject).length > 0 && (
        <div className="card p-6">
          <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
            <BookOpen className="w-5 h-5" /> Répartition par sujet
          </h2>
          <div className="space-y-3">
            {Object.entries(stats.bySubject)
              .sort(([, a], [, b]) => b - a)
              .map(([subject, minutes]) => {
                const percentage = (minutes / stats.totalStudyMinutes) * 100;
                const sessions = stats.slots.filter(s => s.subject === subject);
                const avgDifficulty = sessions.filter(s => s.slot_type !== 'break').length > 0
                  ? Math.round(sessions.filter(s => s.slot_type !== 'break').reduce((sum, s) => sum + (['easy', 'medium', 'hard', 'very_hard'].indexOf(s.difficulty) || 0), 0) / sessions.filter(s => s.slot_type !== 'break').length)
                  : 0;
                
                return (
                  <div key={subject} className="space-y-2">
                    <div className="flex items-center justify-between cursor-pointer" onClick={() => setExpandedSubject(expandedSubject === subject ? null : subject)}>
                      <div className="flex-1 min-w-0">
                        <p className="font-medium truncate">{subject}</p>
                        <p className="text-sm text-gray-500">{Math.round(minutes / 60)}h {minutes % 60}m</p>
                      </div>
                      <div className="flex items-center gap-3">
                        <div className="text-right">
                          <div className="text-sm font-semibold">{percentage.toFixed(0)}%</div>
                          <div className="text-xs text-gray-500">{sessions.length} sessions</div>
                        </div>
                      </div>
                    </div>
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div
                        className="bg-gradient-to-r from-primary-500 to-primary-600 h-2 rounded-full transition-all"
                        style={{ width: `${percentage}%` }}
                      />
                    </div>
                    {expandedSubject === subject && (
                      <div className="mt-3 p-3 bg-gray-50 rounded-lg space-y-1">
                        {sessions.map((slot, idx) => (
                          <div key={idx} className="text-xs flex items-center gap-2 p-1">
                            <span style={{ color: SLOT_COLORS[slot.slot_type].bg }}>■</span>
                            <span className="text-gray-600">{['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim'][slot.day_of_week]}</span>
                            <span className="font-mono text-gray-700">{slot.start_time}–{slot.end_time}</span>
                            <span className="ml-auto text-right">{SLOT_COLORS[slot.slot_type].name}</span>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                );
              })}
          </div>
        </div>
      )}
    </div>
  );
}
