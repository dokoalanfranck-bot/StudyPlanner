import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useAuth } from '../context/AuthContext';
import { BookOpen, Globe, LogOut, Menu, X, Shield } from 'lucide-react';
import { useState } from 'react';

export default function Navbar() {
  const { t, i18n } = useTranslation();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);

  const toggleLang = () => {
    const newLang = i18n.language === 'fr' ? 'en' : 'fr';
    i18n.changeLanguage(newLang);
    localStorage.setItem('lang', newLang);
  };

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const navLinks = user
    ? [
        { to: '/upload', label: t('nav.upload') },
        { to: '/preferences', label: t('nav.preferences') },
        { to: '/generate', label: t('nav.myPlans') },
        { to: '/calendar', label: t('nav.calendar') },
      ]
    : [];

  return (
    <nav className="bg-white shadow-sm border-b border-gray-200 sticky top-0 z-50">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-16 items-center">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-2 text-primary-600 font-bold text-xl">
            <BookOpen className="w-6 h-6" />
            {t('app.title')}
          </Link>

          {/* Desktop nav */}
          <div className="hidden md:flex items-center gap-6">
            {navLinks.map((link) => (
              <Link
                key={link.to}
                to={link.to}
                className="text-gray-600 hover:text-primary-600 font-medium transition-colors"
              >
                {link.label}
              </Link>
            ))}

            {/* Admin link */}
            {user?.is_admin && (
              <Link
                to="/admin"
                className="flex items-center gap-1 text-red-600 hover:text-red-700 font-medium transition-colors"
              >
                <Shield className="w-4 h-4" />
                Admin
              </Link>
            )}

            <button onClick={toggleLang} className="flex items-center gap-1 text-gray-500 hover:text-primary-600">
              <Globe className="w-4 h-4" />
              {i18n.language.toUpperCase()}
            </button>

            {user ? (
              <div className="flex items-center gap-3">
                <span className="text-sm text-gray-500">{user.full_name}</span>
                <button onClick={handleLogout} className="btn-secondary text-sm flex items-center gap-1">
                  <LogOut className="w-4 h-4" />
                  {t('nav.logout')}
                </button>
              </div>
            ) : (
              <div className="flex items-center gap-2">
                <Link to="/login" className="btn-secondary text-sm">{t('nav.login')}</Link>
                <Link to="/register" className="btn-primary text-sm">{t('nav.register')}</Link>
              </div>
            )}
          </div>

          {/* Mobile menu button */}
          <button
            className="md:hidden p-2"
            onClick={() => setMobileOpen(!mobileOpen)}
          >
            {mobileOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>
      </div>

      {/* Mobile menu */}
      {mobileOpen && (
        <div className="md:hidden bg-white border-t border-gray-200 px-4 py-4 space-y-3">
          {navLinks.map((link) => (
            <Link
              key={link.to}
              to={link.to}
              className="block text-gray-600 hover:text-primary-600 font-medium"
              onClick={() => setMobileOpen(false)}
            >
              {link.label}
            </Link>
          ))}
          {user?.is_admin && (
            <Link
              to="/admin"
              className="flex items-center gap-1 text-red-600 font-medium"
              onClick={() => setMobileOpen(false)}
            >
              <Shield className="w-4 h-4" /> Admin
            </Link>
          )}
          <button onClick={toggleLang} className="flex items-center gap-1 text-gray-500">
            <Globe className="w-4 h-4" /> {i18n.language.toUpperCase()}
          </button>
          {user ? (
            <button onClick={handleLogout} className="btn-danger text-sm w-full">
              {t('nav.logout')}
            </button>
          ) : (
            <div className="space-y-2">
              <Link to="/login" className="block btn-secondary text-sm text-center" onClick={() => setMobileOpen(false)}>
                {t('nav.login')}
              </Link>
              <Link to="/register" className="block btn-primary text-sm text-center" onClick={() => setMobileOpen(false)}>
                {t('nav.register')}
              </Link>
            </div>
          )}
        </div>
      )}
    </nav>
  );
}
