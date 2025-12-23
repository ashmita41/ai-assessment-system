# AI Assessment System - Web Client

Professional React frontend application for the AI Assessment System with best practices layout, Redux Toolkit, and React Router.

## 🚀 Tech Stack

- **React 19** - UI library
- **Vite** - Build tool
- **Material UI (MUI)** - React component library
- **Material Icons** - Icon library
- **Redux Toolkit** - State management
- **React Router** - Client-side routing
- **Axios** - HTTP client
- **Tailwind CSS** - Utility-first CSS (for custom styles)

## 📦 Installation

```bash
# Install dependencies
npm install

# Copy environment variables
cp .env.example .env

# Start development server
npm run dev
```

The app will be available at `http://localhost:3000`

## 🏗️ Project Structure

```
src/
├── api/                    # API client and endpoints
│   ├── axiosClient.js      # Axios configuration with interceptors
│   └── endpoints.js        # All API endpoint definitions
├── components/
│   └── layout/            # Layout components
│       ├── Navbar.jsx      # Navigation bar (MUI AppBar)
│       ├── Footer.jsx     # Footer component (MUI)
│       └── Layout.jsx     # Main layout wrapper
├── pages/                  # Page components
│   └── Dashboard.jsx      # Dashboard page (MUI Cards)
├── store/                  # Redux store
│   ├── store.js           # Store configuration
│   └── slices/            # Redux slices
│       ├── authSlice.js   # Authentication state
│       └── dashboardSlice.js # Dashboard state
├── theme/                  # Material UI theme
│   └── theme.js           # Custom MUI theme configuration
├── App.jsx                 # Root component with ThemeProvider
├── main.jsx               # Entry point
└── index.css              # Global styles
```

## ✨ Features

### Phase 1 (Current)
- ✅ Material UI components and icons
- ✅ Professional Navbar with MUI AppBar
- ✅ Footer with MUI components
- ✅ Responsive layout (mobile-first)
- ✅ Role-based navigation (Teacher/Student)
- ✅ Dashboard with MUI Cards and Typography
- ✅ Redux Toolkit for state management
- ✅ React Router for navigation
- ✅ API integration ready
- ✅ Loading and error states (MUI CircularProgress, Alert)
- ✅ Custom MUI theme

### Phase 2 (Coming Soon)
- Review Queue page
- Upload page
- Results page
- History page
- Analytics page

## 🎨 Design Features

### Material UI Integration
- **MUI Components**: AppBar, Card, Button, Typography, Grid, etc.
- **MUI Icons**: Material Icons for all UI elements
- **Custom Theme**: Brand colors and typography
- **Responsive**: Mobile-first design with MUI breakpoints

### Navbar
- MUI AppBar with sticky positioning
- Logo and branding with Avatar
- Role-based menu items with icons
- User menu dropdown (MUI Menu)
- Mobile drawer menu (MUI Drawer)
- Active route highlighting

### Footer
- MUI Container and Grid layout
- Company information section
- Quick links (Product, Company, Support)
- Social media icons (MUI IconButton)
- Copyright notice
- Responsive grid layout

### Dashboard
- MUI Cards for statistics
- MUI Typography for text
- MUI Grid for responsive layout
- MUI CircularProgress for loading
- MUI Alert for errors
- Avatar icons for visual elements

## 🔌 API Integration

The frontend connects to the backend API at `http://localhost:8000`.

All API calls are configured in:
- `src/api/axiosClient.js` - Axios instance with interceptors
- `src/api/endpoints.js` - Endpoint definitions

Backend response format:
```json
{
  "status": "success",
  "message": "...",
  "data": { ... },
  "timestamp": "..."
}
```

## 🧩 State Management

Redux Toolkit is used for state management:

- **authSlice** - User authentication and role
- **dashboardSlice** - Dashboard data and loading states

## 🎯 Best Practices

- ✅ Component-based architecture
- ✅ Separation of concerns (API, components, state)
- ✅ Reusable components
- ✅ Consistent naming conventions
- ✅ Responsive design
- ✅ Error handling
- ✅ Loading states
- ✅ Type-safe API calls
- ✅ Clean code structure

## 📱 Responsive Design

The application is fully responsive:
- Mobile (< 768px)
- Tablet (768px - 1024px)
- Desktop (> 1024px)

## 🛠️ Development

### Role Switching

In development mode, you can switch between teacher and student roles using the user menu dropdown.

### Redux DevTools

Redux DevTools are enabled in development mode. Install the browser extension to inspect state.

## 📄 License

MIT
