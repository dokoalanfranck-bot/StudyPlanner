import i18n from 'i18next';
import { initReactI18next } from 'react-i18next';

const resources = {
  fr: {
    translation: {
      app: { title: 'StudyPlanner', subtitle: 'Emploi du temps d\'étude personnalisé' },
      nav: {
        home: 'Accueil', upload: 'Upload', preferences: 'Préférences',
        calendar: 'Calendrier', login: 'Connexion', register: 'Inscription',
        logout: 'Déconnexion', myPlans: 'Mes plannings',
      },
      auth: {
        loginTitle: 'Connexion', registerTitle: 'Créer un compte',
        email: 'Email', password: 'Mot de passe', fullName: 'Nom complet',
        loginBtn: 'Se connecter', registerBtn: 'S\'inscrire',
        noAccount: 'Pas de compte ?', hasAccount: 'Déjà un compte ?',
      },
      upload: {
        title: 'Uploader votre emploi du temps',
        dropzone: 'Glissez-déposez votre PDF ici, ou cliquez pour sélectionner',
        maxSize: 'Max 10 Mo – PDF uniquement',
        uploading: 'Extraction en cours...',
        success: 'Emploi du temps extrait avec succès !',
        error: 'Erreur lors de l\'extraction',
        courses: 'Cours extraits',
        validate: 'Valider et continuer',
      },
      subjects: {
        title: 'Vos matières',
        difficulty: 'Difficulté',
        easy: 'Facile', medium: 'Moyen', hard: 'Difficile', very_hard: 'Très difficile',
        save: 'Enregistrer les difficultés',
      },
      preferences: {
        title: 'Préférences d\'étude',
        studyStart: 'Heure de début', studyEnd: 'Heure de fin',
        minBreak: 'Pause minimum (min)', maxBlock: 'Bloc d\'étude max (min)',
        freeWeekend: 'Week-end libre', freeSaturday: 'Samedi libre',
        freeSunday: 'Dimanche libre', save: 'Enregistrer',
      },
      generate: {
        title: 'Générer votre planning',
        selectSchedule: 'Sélectionnez un emploi du temps',
        variant: 'Variante',
        generateBtn: 'Générer le planning',
        generating: 'Génération en cours...',
        premiumOnly: 'Premium requis pour plus de variantes',
      },
      calendar: {
        title: 'Votre planning d\'étude',
        study: 'Étude', review: 'Révision', break: 'Pause',
        exportPdf: 'Exporter en PDF', exportExcel: 'Exporter en Excel',
        noPlans: 'Aucun planning généré. Commencez par uploader un emploi du temps.',
      },
      days: ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'],
    },
  },
  en: {
    translation: {
      app: { title: 'StudyPlanner', subtitle: 'Personalized study schedule' },
      nav: {
        home: 'Home', upload: 'Upload', preferences: 'Preferences',
        calendar: 'Calendar', login: 'Login', register: 'Register',
        logout: 'Logout', myPlans: 'My Plans',
      },
      auth: {
        loginTitle: 'Login', registerTitle: 'Create Account',
        email: 'Email', password: 'Password', fullName: 'Full Name',
        loginBtn: 'Login', registerBtn: 'Register',
        noAccount: 'No account?', hasAccount: 'Already have an account?',
      },
      upload: {
        title: 'Upload your schedule',
        dropzone: 'Drag & drop your PDF here, or click to select',
        maxSize: 'Max 10 MB – PDF only',
        uploading: 'Extracting...',
        success: 'Schedule extracted successfully!',
        error: 'Extraction error',
        courses: 'Extracted courses',
        validate: 'Validate and continue',
      },
      subjects: {
        title: 'Your subjects',
        difficulty: 'Difficulty',
        easy: 'Easy', medium: 'Medium', hard: 'Hard', very_hard: 'Very Hard',
        save: 'Save difficulties',
      },
      preferences: {
        title: 'Study Preferences',
        studyStart: 'Start time', studyEnd: 'End time',
        minBreak: 'Min break (min)', maxBlock: 'Max study block (min)',
        freeWeekend: 'Free weekend', freeSaturday: 'Free Saturday',
        freeSunday: 'Free Sunday', save: 'Save',
      },
      generate: {
        title: 'Generate your schedule',
        selectSchedule: 'Select a schedule',
        variant: 'Variant',
        generateBtn: 'Generate schedule',
        generating: 'Generating...',
        premiumOnly: 'Premium required for more variants',
      },
      calendar: {
        title: 'Your study plan',
        study: 'Study', review: 'Review', break: 'Break',
        exportPdf: 'Export as PDF', exportExcel: 'Export as Excel',
        noPlans: 'No plans generated yet. Start by uploading a schedule.',
      },
      days: ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'],
    },
  },
};

i18n.use(initReactI18next).init({
  resources,
  lng: localStorage.getItem('lang') || 'fr',
  fallbackLng: 'fr',
  interpolation: { escapeValue: false },
});

export default i18n;
