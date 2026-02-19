import { useState } from 'react';
import { useDispatch, useSelector } from 'react-redux';
import { loginStart, loginSuccess, loginFailure } from '../store/slices/authSlice';
import { authClient } from '../api/authClient';

/**
 * Registration form component for new user accounts.
 */
export function RegisterForm() {
  const dispatch = useDispatch();
  const loading = useSelector((state) => state.auth.loading);
  const error = useSelector((state) => state.auth.error);

  const [formData, setFormData] = useState({
    email: '',
    password: '',
    confirmPassword: '',
    first_name: '',
    last_name: '',
  });
  const [touched, setTouched] = useState({
    email: false,
    password: false,
    confirmPassword: false,
    first_name: false,
    last_name: false,
  });
  const [fieldErrors, setFieldErrors] = useState({
    email: '',
    password: '',
    confirmPassword: '',
    first_name: '',
    last_name: '',
  });

  const validators = {
    email: (value) => {
      if (!value) return 'Email is required';
      const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
      if (!emailRegex.test(value)) return 'Please enter a valid email address';
      return '';
    },
    password: (value) => {
      if (!value) return 'Password is required';
      if (value.length < 6) return 'Password must be at least 6 characters';
      if (!/(?=.*[a-z])(?=.*[A-Z])/.test(value)) {
        return 'Password must contain at least one uppercase and one lowercase letter';
      }
      if (!/(?=.*\d)/.test(value)) {
        return 'Password must contain at least one number';
      }
      return '';
    },
    confirmPassword: (value) => {
      if (!value) return 'Please confirm your password';
      if (value !== formData.password) return 'Passwords do not match';
      return '';
    },
    first_name: (value) => {
      if (!value) return 'First name is required';
      if (value.length < 2) return 'First name must be at least 2 characters';
      if (!/^[a-zA-Z\s]+$/.test(value)) {
        return 'First name can only contain letters';
      }
      return '';
    },
    last_name: (value) => {
      if (!value) return 'Last name is required';
      if (value.length < 2) return 'Last name must be at least 2 characters';
      if (!/^[a-zA-Z\s]+$/.test(value)) {
        return 'Last name can only contain letters';
      }
      return '';
    },
  };

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));

    // Clear field error when user types
    if (fieldErrors[name]) {
      setFieldErrors((prev) => ({ ...prev, [name]: '' }));
    }
    // Clear global auth error when user types
    if (error) {
      dispatch({ type: 'auth/clearError' });
    }
  };

  const handleBlur = (fieldName) => {
    setTouched((prev) => ({ ...prev, [fieldName]: true }));

    const errorMsg = validators[fieldName]?.(formData[fieldName]);
    if (errorMsg) {
      setFieldErrors((prev) => ({ ...prev, [fieldName]: errorMsg }));
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    // Mark all fields as touched
    setTouched({
      email: true,
      password: true,
      confirmPassword: true,
      first_name: true,
      last_name: true,
    });

    // Validate all fields
    const errors = {};
    Object.keys(validators).forEach((key) => {
      const errorMsg = validators[key](formData[key]);
      if (errorMsg) errors[key] = errorMsg;
    });

    setFieldErrors((prev) => ({ ...prev, ...errors }));

    if (Object.keys(errors).length > 0) {
      return;
    }

    dispatch(loginStart());

    try {
      const response = await authClient.register({
        email: formData.email,
        password: formData.password,
        first_name: formData.first_name,
        last_name: formData.last_name,
      });
      dispatch(loginSuccess({
        token: response.access_token,
        user: response.user,
      }));
    } catch (err) {
      dispatch(loginFailure(err.message || 'Registration failed'));
    }
  };

  const isFormValid =
    !fieldErrors.email &&
    !fieldErrors.password &&
    !fieldErrors.confirmPassword &&
    !fieldErrors.first_name &&
    !fieldErrors.last_name &&
    formData.email &&
    formData.password &&
    formData.confirmPassword &&
    formData.first_name &&
    formData.last_name;

  return (
    <form onSubmit={handleSubmit} className="space-y-4" noValidate>
      {error && (
        <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/20 text-red-500 dark:text-red-400 text-sm">
          {error}
        </div>
      )}

      {/* Name Fields */}
      <div className="grid grid-cols-2 gap-3">
        <div>
          <label htmlFor="first_name" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            First Name
          </label>
          <input
            id="first_name"
            name="first_name"
            type="text"
            autoComplete="given-name"
            required
            value={formData.first_name}
            onChange={handleChange}
            onBlur={() => handleBlur('first_name')}
            className={`w-full px-4 py-2.5 rounded-lg border bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-all ${
              touched.first_name && fieldErrors.first_name
                ? 'border-red-500 dark:border-red-500 focus:ring-red-500'
                : 'border-gray-300 dark:border-gray-600 focus:border-purple-500'
            }`}
            placeholder="John"
            disabled={loading}
          />
          {touched.first_name && fieldErrors.first_name && (
            <p className="mt-1 text-sm text-red-500 dark:text-red-400">{fieldErrors.first_name}</p>
          )}
        </div>

        <div>
          <label htmlFor="last_name" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1">
            Last Name
          </label>
          <input
            id="last_name"
            name="last_name"
            type="text"
            autoComplete="family-name"
            required
            value={formData.last_name}
            onChange={handleChange}
            onBlur={() => handleBlur('last_name')}
            className={`w-full px-4 py-2.5 rounded-lg border bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-all ${
              touched.last_name && fieldErrors.last_name
                ? 'border-red-500 dark:border-red-500 focus:ring-red-500'
                : 'border-gray-300 dark:border-gray-600 focus:border-purple-500'
            }`}
            placeholder="Doe"
            disabled={loading}
          />
          {touched.last_name && fieldErrors.last_name && (
            <p className="mt-1 text-sm text-red-500 dark:text-red-400">{fieldErrors.last_name}</p>
          )}
        </div>
      </div>

      {/* Email Field */}
      <div>
        <label htmlFor="register-email" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
          Email Address
        </label>
        <input
          id="register-email"
          name="email"
          type="email"
          autoComplete="email"
          required
          value={formData.email}
          onChange={handleChange}
          onBlur={() => handleBlur('email')}
          className={`w-full px-4 py-2.5 rounded-lg border bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-all ${
            touched.email && fieldErrors.email
              ? 'border-red-500 dark:border-red-500 focus:ring-red-500'
              : 'border-gray-300 dark:border-gray-600 focus:border-purple-500'
          }`}
          placeholder="you@example.com"
          disabled={loading}
        />
        {touched.email && fieldErrors.email && (
          <p className="mt-1 text-sm text-red-500 dark:text-red-400">{fieldErrors.email}</p>
        )}
      </div>

      {/* Password Field */}
      <div>
        <label htmlFor="register-password" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
          Password
        </label>
        <input
          id="register-password"
          name="password"
          type="password"
          autoComplete="new-password"
          required
          value={formData.password}
          onChange={handleChange}
          onBlur={() => handleBlur('password')}
          className={`w-full px-4 py-2.5 rounded-lg border bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-all ${
            touched.password && fieldErrors.password
              ? 'border-red-500 dark:border-red-500 focus:ring-red-500'
              : 'border-gray-300 dark:border-gray-600 focus:border-purple-500'
          }`}
          placeholder="•••••••••"
          disabled={loading}
        />
        {touched.password && fieldErrors.password && (
          <p className="mt-1 text-sm text-red-500 dark:text-red-400">{fieldErrors.password}</p>
        )}
        <p className="mt-1 text-xs text-gray-500 dark:text-gray-400">
          Must be 6+ characters with uppercase, lowercase, and number
        </p>
      </div>

      {/* Confirm Password Field */}
      <div>
        <label htmlFor="confirmPassword" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-1.5">
          Confirm Password
        </label>
        <input
          id="confirmPassword"
          name="confirmPassword"
          type="password"
          autoComplete="new-password"
          required
          value={formData.confirmPassword}
          onChange={handleChange}
          onBlur={() => handleBlur('confirmPassword')}
          className={`w-full px-4 py-2.5 rounded-lg border bg-white dark:bg-gray-800 text-gray-900 dark:text-white focus:ring-2 focus:ring-purple-500 focus:border-transparent transition-all ${
            touched.confirmPassword && fieldErrors.confirmPassword
              ? 'border-red-500 dark:border-red-500 focus:ring-red-500'
              : 'border-gray-300 dark:border-gray-600 focus:border-purple-500'
          }`}
          placeholder="•••••••••"
          disabled={loading}
        />
        {touched.confirmPassword && fieldErrors.confirmPassword && (
          <p className="mt-1 text-sm text-red-500 dark:text-red-400">{fieldErrors.confirmPassword}</p>
        )}
      </div>

      <button
        type="submit"
        disabled={loading || !isFormValid}
        className="w-full py-3 px-4 rounded-lg bg-gradient-to-r from-indigo-600 to-blue-600 hover:from-indigo-700 hover:to-blue-700 text-white font-medium focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed transition-all transform hover:scale-[1.01] active:scale-[0.99]"
      >
        {loading ? (
          <span className="flex items-center justify-center">
            <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 1 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
            Creating account...
          </span>
        ) : (
          'Create Account'
        )}
      </button>
    </form>
  );
}
