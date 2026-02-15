# Sitekick Widget Integration

This directory contains the embeddable chat widget for Sitekick.

## Files

- `sitekick-loader.js`: The lightweight script users add to their website.
- `widget-app.html`: The actual chat application loaded inside an iframe.

## How to Test Locally

1. **Start the Backend**
   Ensure your FastAPI backend is running on port 8000:
   ```bash
   # From /sitekick/backend
   python3 -m uvicorn app.main:app --reload
   ```

2. **Create a Test Page**
   Create a file named `test-widget.html` in the `backend/static` folder (or anywhere served by a web server):
   ```html
   <!DOCTYPE html>
   <html lang="en">
   <head>
       <meta charset="UTF-8">
       <title>Sitekick Test</title>
       <style>body { font-family: sans-serif; padding: 2rem; }</style>
   </head>
   <body>
       <h1>Sitekick Integration Test</h1>
       <p>The chat widget should render in the bottom-right corner.</p>

       <!-- Sitekick Loader -->
       <script 
           src="http://localhost:8000/static/sitekick-loader.js"
           data-site-id="https://sitekick.ai" 
           data-api-key="sk_test_123"
       ></script>
   </body>
   </html>
   ```

3. **Run**
   Open `http://localhost:8000/static/test-widget.html` in your browser.
   
   *Note: Using `localhost` avoids CORS issues during development.*

## Configuration

To deploy to production:
1. Update `WIDGET_HOST` in `sitekick-loader.js` to your production domain.
2. Ensure `widget-app.html` is accessible at that host.
3. Configure `API_URL` in `widget-app.html` if the API is on a different domain.
