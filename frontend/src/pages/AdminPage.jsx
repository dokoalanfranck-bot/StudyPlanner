import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  adminStats, adminUsers, adminSetPlan,
  adminToggleAdmin, adminToggleActive, promoteSelf,
} from '../api';
import {
  Users, Crown, UserCheck, Calendar, BookOpen,
  Shield, ShieldOff, ToggleLeft, ToggleRight, RefreshCw,
  ChevronUp, ChevronDown, Search,
} from 'lucide-react';
import toast from 'react-hot-toast';

// ── Stat card ────────────────────────────────────────────────────────────────

function StatCard({ icon: Icon, label, value, color }) {
  return (
    <div className="bg-white rounded-xl border border-gray-200 shadow-sm p-5 flex items-center gap-4">
      <div className={`p-3 rounded-xl ${color}`}>
        <Icon className="w-6 h-6 text-white" />
      </div>
      <div>
        <p className="text-sm text-gray-500">{label}</p>
        <p className="text-2xl font-bold text-gray-900">{value}</p>
      </div>
    </div>
  );
}

// ── Badge ────────────────────────────────────────────────────────────────────

function PlanBadge({ plan }) {
  return plan === 'premium' ? (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-amber-100 text-amber-700">
      <Crown className="w-3 h-3" /> Premium
    </span>
  ) : (
    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-gray-100 text-gray-600">
      Free
    </span>
  );
}

// ── Main ─────────────────────────────────────────────────────────────────────

export default function AdminPage() {
  const { user, loginUser } = useAuth();
  const navigate = useNavigate();

  const [stats, setStats] = useState(null);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [sortField, setSortField] = useState('created_at');
  const [sortDir, setSortDir] = useState('desc');
  const [promoting, setPromoting] = useState(false);

  // Redirect non-admin after data load
  useEffect(() => {
    if (!user) return;
    if (!user.is_admin) {
      toast.error('Accès réservé aux administrateurs');
      navigate('/');
    }
  }, [user, navigate]);

  const loadData = async () => {
    setLoading(true);
    try {
      const [statsRes, usersRes] = await Promise.all([adminStats(), adminUsers()]);
      setStats(statsRes.data);
      setUsers(usersRes.data);
    } catch {
      toast.error('Erreur de chargement');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (user?.is_admin) loadData();
  }, [user]);

  // ── Promote self (bootstrap) ────────────────────────────────────────────
  const handlePromoteSelf = async () => {
    setPromoting(true);
    try {
      await promoteSelf();
      toast.success('Vous êtes maintenant admin ! Rechargement...');
      window.location.reload();
    } catch {
      toast.error('Erreur lors de la promotion');
    } finally {
      setPromoting(false);
    }
  };

  // ── Actions ─────────────────────────────────────────────────────────────
  const handleSetPlan = async (userId, plan) => {
    try {
      const res = await adminSetPlan(userId, plan);
      setUsers(prev => prev.map(u => u.id === userId ? res.data : u));
      toast.success(`Plan mis à jour → ${plan}`);
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Erreur');
    }
  };

  const handleToggleAdmin = async (userId) => {
    try {
      const res = await adminToggleAdmin(userId);
      setUsers(prev => prev.map(u => u.id === userId ? res.data : u));
      toast.success('Statut admin modifié');
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Erreur');
    }
  };

  const handleToggleActive = async (userId) => {
    try {
      const res = await adminToggleActive(userId);
      setUsers(prev => prev.map(u => u.id === userId ? res.data : u));
      toast.success('Statut actif modifié');
    } catch (e) {
      toast.error(e.response?.data?.detail || 'Erreur');
    }
  };

  // ── Sort / filter ─────────────────────────────────────────────────────────
  const toggleSort = (field) => {
    if (sortField === field) setSortDir(d => d === 'asc' ? 'desc' : 'asc');
    else { setSortField(field); setSortDir('asc'); }
  };

  const SortIcon = ({ field }) => {
    if (sortField !== field) return null;
    return sortDir === 'asc'
      ? <ChevronUp className="w-3 h-3 inline ml-1" />
      : <ChevronDown className="w-3 h-3 inline ml-1" />;
  };

  const filtered = users
    .filter(u =>
      u.email.toLowerCase().includes(search.toLowerCase()) ||
      u.full_name.toLowerCase().includes(search.toLowerCase())
    )
    .sort((a, b) => {
      let av = a[sortField], bv = b[sortField];
      if (typeof av === 'string') av = av.toLowerCase(), bv = bv.toLowerCase();
      if (av < bv) return sortDir === 'asc' ? -1 : 1;
      if (av > bv) return sortDir === 'asc' ? 1 : -1;
      return 0;
    });

  // ── Not admin yet ────────────────────────────────────────────────────────
  if (user && !user.is_admin) {
    return (
      <div className="max-w-md mx-auto mt-20 text-center space-y-4">
        <Shield className="w-12 h-12 text-gray-400 mx-auto" />
        <h2 className="text-xl font-bold text-gray-700">Accès admin requis</h2>
        <p className="text-gray-500">Vous n'avez pas encore les droits admin.</p>
        <button
          onClick={handlePromoteSelf}
          disabled={promoting}
          className="btn-primary w-full"
        >
          {promoting ? 'En cours...' : 'Me promouvoir admin (bootstrap)'}
        </button>
      </div>
    );
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <RefreshCw className="w-8 h-8 animate-spin text-primary-500" />
      </div>
    );
  }

  return (
    <div className="space-y-8">

      {/* Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="bg-red-100 p-2 rounded-xl">
            <Shield className="w-6 h-6 text-red-600" />
          </div>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Dashboard Admin</h1>
            <p className="text-sm text-gray-500">Gestion des utilisateurs et de la plateforme</p>
          </div>
        </div>
        <button onClick={loadData} className="btn-secondary flex items-center gap-2 text-sm">
          <RefreshCw className="w-4 h-4" /> Actualiser
        </button>
      </div>

      {/* Stats */}
      {stats && (
        <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
          <StatCard icon={Users} label="Utilisateurs" value={stats.total_users} color="bg-blue-500" />
          <StatCard icon={Crown} label="Premium" value={stats.premium_users} color="bg-amber-500" />
          <StatCard icon={UserCheck} label="Free" value={stats.free_users} color="bg-gray-500" />
          <StatCard icon={Calendar} label="Emplois du temps" value={stats.total_schedules} color="bg-green-500" />
          <StatCard icon={BookOpen} label="Plannings générés" value={stats.total_plans} color="bg-purple-500" />
        </div>
      )}

      {/* Users table */}
      <div className="bg-white rounded-2xl border border-gray-200 shadow-sm overflow-hidden">
        {/* Toolbar */}
        <div className="p-4 border-b border-gray-200 flex items-center gap-3">
          <Search className="w-4 h-4 text-gray-400" />
          <input
            type="text"
            placeholder="Rechercher par nom ou email..."
            value={search}
            onChange={e => setSearch(e.target.value)}
            className="flex-1 text-sm outline-none placeholder-gray-400"
          />
          <span className="text-sm text-gray-400">{filtered.length} résultat(s)</span>
        </div>

        {/* Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-50 border-b border-gray-200">
              <tr>
                <th
                  className="text-left px-4 py-3 font-semibold text-gray-600 cursor-pointer select-none"
                  onClick={() => toggleSort('full_name')}
                >
                  Utilisateur <SortIcon field="full_name" />
                </th>
                <th
                  className="text-left px-4 py-3 font-semibold text-gray-600 cursor-pointer select-none"
                  onClick={() => toggleSort('plan')}
                >
                  Plan <SortIcon field="plan" />
                </th>
                <th className="text-center px-4 py-3 font-semibold text-gray-600">
                  Admin
                </th>
                <th className="text-center px-4 py-3 font-semibold text-gray-600">
                  Actif
                </th>
                <th className="text-center px-4 py-3 font-semibold text-gray-600">
                  Plannings
                </th>
                <th
                  className="text-left px-4 py-3 font-semibold text-gray-600 cursor-pointer select-none"
                  onClick={() => toggleSort('created_at')}
                >
                  Inscrit le <SortIcon field="created_at" />
                </th>
                <th className="text-right px-4 py-3 font-semibold text-gray-600">
                  Actions
                </th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-100">
              {filtered.length === 0 ? (
                <tr>
                  <td colSpan={7} className="text-center py-12 text-gray-400">Aucun utilisateur</td>
                </tr>
              ) : (
                filtered.map(u => (
                  <tr key={u.id} className={`hover:bg-gray-50 transition-colors ${!u.is_active ? 'opacity-50' : ''}`}>
                    {/* User info */}
                    <td className="px-4 py-3">
                      <div className="font-medium text-gray-900 flex items-center gap-2">
                        {u.is_admin && <Shield className="w-3.5 h-3.5 text-red-500 flex-shrink-0" />}
                        {u.full_name}
                        {u.id === user?.id && (
                          <span className="text-xs text-primary-500 font-normal">(vous)</span>
                        )}
                      </div>
                      <div className="text-gray-400 text-xs">{u.email}</div>
                    </td>

                    {/* Plan */}
                    <td className="px-4 py-3"><PlanBadge plan={u.plan} /></td>

                    {/* Admin */}
                    <td className="px-4 py-3 text-center">
                      {u.is_admin
                        ? <span className="text-green-600 font-semibold text-xs">✓</span>
                        : <span className="text-gray-300 text-xs">—</span>
                      }
                    </td>

                    {/* Active */}
                    <td className="px-4 py-3 text-center">
                      {u.is_active
                        ? <span className="text-green-600 font-semibold text-xs">✓</span>
                        : <span className="text-red-400 text-xs">✗</span>
                      }
                    </td>

                    {/* Schedules */}
                    <td className="px-4 py-3 text-center text-gray-600">
                      <span className="font-medium">{u.schedules_count}</span>
                      <span className="text-gray-400"> / </span>
                      <span className="text-gray-500">{u.plans_count} plans</span>
                    </td>

                    {/* Date */}
                    <td className="px-4 py-3 text-gray-500 text-xs whitespace-nowrap">
                      {new Date(u.created_at).toLocaleDateString('fr-FR', {
                        day: '2-digit', month: 'short', year: 'numeric',
                      })}
                    </td>

                    {/* Actions */}
                    <td className="px-4 py-3">
                      <div className="flex items-center justify-end gap-1 flex-wrap">
                        {/* Plan toggle */}
                        {u.plan === 'free' ? (
                          <button
                            onClick={() => handleSetPlan(u.id, 'premium')}
                            className="inline-flex items-center gap-1 px-2 py-1 text-xs rounded-lg bg-amber-50 text-amber-700 hover:bg-amber-100 border border-amber-200 transition"
                            title="Passer en Premium"
                          >
                            <Crown className="w-3 h-3" /> Premium
                          </button>
                        ) : (
                          <button
                            onClick={() => handleSetPlan(u.id, 'free')}
                            className="inline-flex items-center gap-1 px-2 py-1 text-xs rounded-lg bg-gray-50 text-gray-600 hover:bg-gray-100 border border-gray-200 transition"
                            title="Rétrograder en Free"
                          >
                            Free
                          </button>
                        )}

                        {/* Toggle admin (can't change self) */}
                        {u.id !== user?.id && (
                          <button
                            onClick={() => handleToggleAdmin(u.id)}
                            className="inline-flex items-center gap-1 px-2 py-1 text-xs rounded-lg bg-red-50 text-red-600 hover:bg-red-100 border border-red-200 transition"
                            title={u.is_admin ? 'Retirer admin' : 'Rendre admin'}
                          >
                            {u.is_admin ? <ShieldOff className="w-3 h-3" /> : <Shield className="w-3 h-3" />}
                            {u.is_admin ? 'Admin ✗' : 'Admin'}
                          </button>
                        )}

                        {/* Toggle active (can't change self) */}
                        {u.id !== user?.id && (
                          <button
                            onClick={() => handleToggleActive(u.id)}
                            className="inline-flex items-center px-2 py-1 text-xs rounded-lg bg-blue-50 text-blue-600 hover:bg-blue-100 border border-blue-200 transition"
                            title={u.is_active ? 'Désactiver' : 'Activer'}
                          >
                            {u.is_active
                              ? <ToggleRight className="w-3.5 h-3.5" />
                              : <ToggleLeft className="w-3.5 h-3.5" />}
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
