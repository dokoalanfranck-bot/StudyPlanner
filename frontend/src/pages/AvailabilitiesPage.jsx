import { useState, useEffect, useMemo } from 'react';
import { useTranslation } from 'react-i18next';
import { getSchedules, getPreferences, updatePreferences } from '../api';
import toast from 'react-hot-toast';
import { Calendar, Clock, ChevronLeft, ChevronRight } from 'lucide-react';

const DAYS = ['Lun', 'Mar', 'Mer', 'Jeu', 'Ven', 'Sam', 'Dim'];
const FULL_DAYS = ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'];
const HOURS = Array.from({ length: 19 }, (_, i) => `${String(i + 6).padStart(2, '0')}:00`);

function timeToMinutes(time) {
  const [h, m] = time.split(':').map(Number);
  return h * 60 + m;
}

function minutesToTime(minutes) {
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}`;
}

export default function AvailabilitiesPage() {
  const { t } = useTranslation();
  const [loading, setLoading] = useState(true);
  const [prefs, setPrefs] = useState(null);
  const [schedules, setSchedules] = useState([]);
  const [selectedSchedule, setSelectedSchedule] = useState(null);
  const [selectedSlots, setSelectedSlots] = useState({});
  const [saving, setSaving] = useState(false);
  const [isMobile, setIsMobile] = useState(window.innerWidth < 768);
  const [mobileDay, setMobileDay] = useState(0);

  useEffect(() => {
    const handleResize = () => setIsMobile(window.innerWidth < 768);
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);

  useEffect(() => {
    Promise.all([getPreferences(), getSchedules()])
      .then(([prefRes, schedRes]) => {
        setPrefs(prefRes.data);
        setSchedules(schedRes.data);
        setSelectedSlots(prefRes.data.available_slots || {});
        if (schedRes.data.length > 0) {
          setSelectedSchedule(schedRes.data[0]);
        }
      })
      .catch(() => toast.error('Erreur chargement'))
      .finally(() => setLoading(false));
  }, []);

  const coursesBySlot = useMemo(() => {
    if (!selectedSchedule?.courses) return {};
    const map = {};
    selectedSchedule.courses.forEach((course) => {
      if (!map[course.day_of_week]) map[course.day_of_week] = [];
      map[course.day_of_week].push(course);
    });
    return map;
  }, [selectedSchedule]);

  const isSlotOccupied = (day, time) => {
    const courses = coursesBySlot[day] || [];
    return courses.some((c) => {
      const slotMin = timeToMinutes(time);
      const courseStart = timeToMinutes(c.start_time);
      const courseEnd = timeToMinutes(c.end_time);
      return slotMin >= courseStart && slotMin < courseEnd;
    });
  };

  const isSlotSelected = (day, time) => {
    const daySlots = selectedSlots[day] || [];
    return daySlots.some((slot) => slot.startsWith(time));
  };

  const toggleSlot = (day, time) => {
    if (isSlotOccupied(day, time)) return;

    const key = String(day);
    const daySlots = selectedSlots[key] || [];
    const slotEnd = minutesToTime(timeToMinutes(time) + 30);
    const slotRange = `${time}-${slotEnd}`;

    if (isSlotSelected(day, time)) {
      setSelectedSlots({
        ...selectedSlots,
        [key]: daySlots.filter((s) => !s.startsWith(time)),
      });
    } else {
      setSelectedSlots({
        ...selectedSlots,
        [key]: [...daySlots, slotRange],
      });
    }
  };

  const handleSave = async () => {
    setSaving(true);
    try {
      const updated = await updatePreferences({ ...prefs, available_slots: selectedSlots });
      setPrefs(updated.data);
      toast.success('✓ Vos créneaux sont enregistrés');
    } catch {
      toast.error('Erreur enregistrement');
    } finally {
      setSaving(false);
    }
  };

  const totalSlots = Object.values(selectedSlots).reduce((sum, arr) => sum + (arr?.length || 0), 0);
  const totalHours = (totalSlots * 30) / 60;

  if (loading) return <div className="text-center py-16 text-gray-400">Chargement...</div>;

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-blue-50 to-slate-50">
      {/* Header */}
      <div className="sticky top-0 z-10 backdrop-blur-md bg-white/80 border-b border-slate-200/50">
        <div className="max-w-6xl mx-auto px-4 py-6 md:py-8">
          <div className="flex items-center gap-3 mb-4">
            <div className="p-2 rounded-lg bg-gradient-to-br from-primary-100 to-primary-50">
              <Calendar className="w-6 h-6 text-primary-600" />
            </div>
            <div>
              <h1 className="text-2xl md:text-3xl font-bold text-slate-900">Vos créneaux libres</h1>
              <p className="text-sm text-slate-500 mt-1">Marquez les moments où vous pouvez étudier</p>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-6xl mx-auto px-4 py-6 md:py-8">
        {/* Schedule selector */}
        {schedules.length > 0 && (
          <div className="mb-8">
            <label className="block text-sm font-semibold text-slate-700 mb-3">Votre emploi du temps</label>
            <select
              className="w-full px-4 py-3 rounded-xl border border-slate-200 bg-white text-slate-900 focus:ring-2 focus:ring-primary-400 focus:border-transparent transition-all"
              value={selectedSchedule?.id || ''}
              onChange={(e) => {
                const s = schedules.find((s) => s.id === e.target.value);
                setSelectedSchedule(s);
              }}
            >
              {schedules.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.original_filename} • {s.courses?.length || 0} cours
                </option>
              ))}
            </select>
          </div>
        )}

        {/* Desktop Calendar */}
        {!isMobile && (
          <div className="card bg-white shadow-sm border border-slate-200 rounded-2xl overflow-hidden">
            {/* Desktop Grid */}
            <div className="overflow-x-auto">
              <div className="inline-block min-w-full">
                <div className="grid gap-px bg-slate-200" style={{ gridTemplateColumns: `60px repeat(7, 1fr)` }}>
                  {/* Empty corner */}
                  <div className="bg-slate-50" />
                  
                  {/* Day headers */}
                  {DAYS.map((day, idx) => (
                    <div key={day} className="bg-gradient-to-b from-primary-50 to-blue-50 px-2 py-4 text-center">
                      <div className="text-sm font-bold text-primary-700">{day}</div>
                      <div className="text-xs text-slate-500 mt-1">
                        {new Date(2026, 2, 30 + idx).getDate()}
                      </div>
                    </div>
                  ))}

                  {/* Time slots */}
                  {HOURS.map((hour) => (
                    <>
                      <div key={`label-${hour}`} className="bg-slate-50 px-2 py-3 text-right">
                        <span className="text-xs font-semibold text-slate-600">{hour}</span>
                      </div>
                      {DAYS.map((_, dayIdx) => {
                        const time = hour;
                        const occupied = isSlotOccupied(dayIdx, time);
                        const selected = !occupied && isSlotSelected(dayIdx, time);

                        return (
                          <div
                            key={`${dayIdx}-${time}`}
                            onClick={() => toggleSlot(dayIdx, time)}
                            className={`h-12 cursor-pointer transition-all duration-200 transform hover:scale-105 ${
                              occupied
                                ? 'bg-gradient-to-br from-rose-100 to-pink-100'
                                : selected
                                ? 'bg-gradient-to-br from-emerald-400 to-teal-400 shadow-md'
                                : 'bg-white hover:bg-slate-50 border border-slate-200'
                            }`}
                          />
                        );
                      })}
                    </>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Mobile Calendar */}
        {isMobile && (
          <div className="space-y-4">
            {/* Day selector */}
            <div className="flex items-center justify-between gap-2 bg-white rounded-xl p-3 shadow-sm border border-slate-200">
              <button
                onClick={() => setMobileDay(Math.max(0, mobileDay - 1))}
                disabled={mobileDay === 0}
                className="p-2 text-slate-600 disabled:opacity-30 transition"
              >
                <ChevronLeft className="w-5 h-5" />
              </button>
              <div className="text-center flex-1">
                <div className="font-bold text-slate-900">{FULL_DAYS[mobileDay]}</div>
                <div className="text-xs text-slate-500">
                  {new Date(2026, 2, 30 + mobileDay).toLocaleDateString('fr-FR')}
                </div>
              </div>
              <button
                onClick={() => setMobileDay(Math.min(6, mobileDay + 1))}
                disabled={mobileDay === 6}
                className="p-2 text-slate-600 disabled:opacity-30 transition"
              >
                <ChevronRight className="w-5 h-5" />
              </button>
            </div>

            {/* Day slots grid */}
            <div className="bg-white rounded-2xl p-4 shadow-sm border border-slate-200 space-y-3">
              {HOURS.map((hour) => {
                const time = hour;
                const occupied = isSlotOccupied(mobileDay, time);
                const selected = !occupied && isSlotSelected(mobileDay, time);

                return (
                  <div
                    key={`mobile-${hour}`}
                    onClick={() => toggleSlot(mobileDay, time)}
                    className={`p-4 rounded-xl transition-all duration-200 cursor-pointer ${
                      occupied
                        ? 'bg-rose-100 text-rose-700 opacity-60'
                        : selected
                        ? 'bg-gradient-to-r from-emerald-400 to-teal-400 text-white shadow-lg'
                        : 'bg-slate-100 text-slate-700 hover:bg-slate-200'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold">{time}</span>
                      <span className="text-xs opacity-75">
                        {occupied ? 'Cours' : selected ? '✓ Disponible' : 'Libre'}
                      </span>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Stats */}
        <div className="mt-8 p-5 rounded-2xl bg-gradient-to-r from-primary-50 to-blue-50 border border-primary-200">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-lg bg-primary-100">
                <Clock className="w-5 h-5 text-primary-600" />
              </div>
              <div>
                <div className="text-2xl font-bold text-primary-700">{totalHours}h</div>
                <div className="text-xs text-primary-600">{totalSlots} créneaux de 30min</div>
              </div>
            </div>
          </div>
        </div>

        {/* Legend */}
        <div className="mt-8 grid grid-cols-2 md:grid-cols-3 gap-3">
          <div className="flex items-center gap-3 p-3 rounded-lg bg-slate-50 border border-slate-200">
            <div className="w-5 h-5 rounded bg-gradient-to-br from-rose-100 to-pink-100" />
            <span className="text-sm text-slate-700">Cours</span>
          </div>
          <div className="flex items-center gap-3 p-3 rounded-lg bg-slate-50 border border-slate-200">
            <div className="w-5 h-5 rounded bg-slate-100" />
            <span className="text-sm text-slate-700">Libre</span>
          </div>
          <div className="flex items-center gap-3 p-3 rounded-lg bg-slate-50 border border-slate-200">
            <div className="w-5 h-5 rounded bg-gradient-to-r from-emerald-400 to-teal-400" />
            <span className="text-sm text-slate-700">Sélectionné</span>
          </div>
        </div>

        {/* Save button */}
        <div className="mt-8">
          <button
            onClick={handleSave}
            disabled={saving}
            className="w-full py-4 rounded-xl bg-gradient-to-r from-primary-500 to-primary-600 text-white font-semibold transition-all duration-300 hover:shadow-lg hover:scale-105 disabled:opacity-60 disabled:scale-100"
          >
            {saving ? '⏳ Enregistrement...' : '✓ Enregistrer mes créneaux'}
          </button>
        </div>

        {/* Info */}
        <div className="mt-6 p-4 rounded-xl bg-blue-50 border border-blue-200 text-sm text-blue-900">
          <strong className="block mb-1">💡 Comment ça marche?</strong>
          <p>Sélectionnez les créneaux où vous êtes vraiment disponible. Votre planning d'étude s'adaptera à VOS horaires.</p>
        </div>

        {/* Advanced settings */}
        {prefs && (
          <details className="mt-8 cursor-pointer group">
            <summary className="p-4 rounded-xl bg-slate-100 hover:bg-slate-200 transition font-semibold text-slate-700 flex items-center gap-2">
              <span>⚙️ Paramètres avancés</span>
              <span className="ml-auto group-open:rotate-180 transition duration-200">▾</span>
            </summary>
            <div className="mt-3 p-4 rounded-xl bg-white border border-slate-200 space-y-4">
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-2">Heure début</label>
                  <input
                    type="time"
                    className="w-full px-3 py-2 rounded-lg border border-slate-200 focus:ring-2 focus:ring-primary-400"
                    value={prefs.study_start_time}
                    onChange={(e) => setPrefs({ ...prefs, study_start_time: e.target.value })}
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-2">Heure fin</label>
                  <input
                    type="time"
                    className="w-full px-3 py-2 rounded-lg border border-slate-200 focus:ring-2 focus:ring-primary-400"
                    value={prefs.study_end_time}
                    onChange={(e) => setPrefs({ ...prefs, study_end_time: e.target.value })}
                  />
                </div>
              </div>
              <div className="space-y-2">
                <label className="flex items-center gap-3 p-2 rounded-lg hover:bg-slate-50 cursor-pointer">
                  <input
                    type="checkbox"
                    className="w-4 h-4"
                    checked={prefs.free_sunday}
                    onChange={(e) => setPrefs({ ...prefs, free_sunday: e.target.checked })}
                  />
                  <span className="text-sm text-slate-700">Dimanche libre</span>
                </label>
              </div>
            </div>
          </details>
        )}
      </div>
    </div>
  );
}
