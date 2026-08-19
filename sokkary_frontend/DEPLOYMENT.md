# Sokkary Frontend Deployment Guide

## Deployment Platform

This frontend is designed for **Cloudflare Pages** deployment.

## Quick Start (Cloudflare Pages)

### Method 1: Direct Upload

1. **Build the Application**
   ```bash
   cd sokkary_frontend
   npm install
   npm run build
   ```

2. **Create Cloudflare Pages Account**
   - Go to [dash.cloudflare.com](https://dash.cloudflare.com)
   - Sign up or log in
   - Navigate to "Workers & Pages"

3. **Create New Project**
   - Click "Create a project"
   - Select "Upload assets"
   - Project name: `sokkary-frontend`

4. **Upload Build**
   - Upload the `dist/` folder
   - Build command: `npm run build`
   - Build output directory: `dist`

5. **Set Environment Variables**
   - `VITE_API_BASE_URL`: Your backend URL (e.g., `https://sokkary-api.onrender.com`)

6. **Deploy**
   - Click "Deploy site"
   - Wait for deployment to complete

### Method 2: Git Integration

1. **Push to GitHub**
   ```bash
   git add .
   git commit -m "Ready for deployment"
   git push
   ```

2. **Create Cloudflare Pages Project**
   - Go to Cloudflare Pages dashboard
   - Click "Create a project"
   - Select "Connect to Git"
   - Select your GitHub repository
   - Select `sokkary_frontend` directory

3. **Configure Build Settings**
   - Build command: `npm run build`
   - Build output directory: `dist`
   - Root directory: `sokkary_frontend`

4. **Set Environment Variables**
   - `VITE_API_BASE_URL`: Your backend URL

5. **Deploy**
   - Click "Save and Deploy"
   - Wait for deployment to complete

## Environment Variables

Required environment variable:

- `VITE_API_BASE_URL` - Backend API URL
  - Development: Uses Vite proxy (no need to set)
  - Production: Set to your backend URL (e.g., `https://sokkary-api.onrender.com`)

## Build Configuration

The application uses Vite for building with the following optimizations:

- **Code Splitting**: Vendor chunks for React, React Router, Axios, Recharts
- **Minification**: Enabled by default
- **Tree Shaking**: Enabled by default
- **Source Maps**: Disabled in production

## SPA Routing

The application uses React Router for client-side routing. Cloudflare Pages is configured to handle SPA routing via:

- `_redirects` file: Redirects all routes to `index.html`
- `_headers` file: Security headers for production

## Custom Domain

To use a custom domain:

1. Go to Cloudflare Pages dashboard
2. Select your project
3. Go to "Custom domains"
4. Add your domain
5. Update DNS records as instructed

## Troubleshooting

**Build Fails:**
- Check Node.js version (should be 18+)
- Run `npm install` to update dependencies
- Check for missing environment variables

**Routing Issues on Refresh:**
- Verify `_redirects` file is in `public/` folder
- Check Cloudflare Pages build configuration

**API Connection Issues:**
- Verify `VITE_API_BASE_URL` is set correctly
- Check CORS configuration on backend
- Verify backend is accessible

**Blank Page:**
- Check browser console for errors
- Verify build completed successfully
- Check environment variables

## Performance Optimization

The application includes:

- Lazy loading for routes
- Code splitting for vendor libraries
- Optimized bundle sizes
- Font preloading
- Image optimization (when images are added)

## Support

For deployment issues:
1. Check Cloudflare Pages build logs
2. Verify environment variables
3. Check browser console for errors
4. Verify backend API is accessible
