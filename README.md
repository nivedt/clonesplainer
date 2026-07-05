# Clonesplainer Backend

Backend API for the Clonesplainer project.

## Setup

1. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and fill in your API keys:
   ```bash
   cp .env.example .env
   ```

4. Run the server:
   ```bash
   python main.py
   ```

## API Endpoints

- `GET /` - Root endpoint
- `GET /health` - Health check

## Services

- **GitHub Service** - Interact with GitHub repositories
- **Qwen Service** - AI text generation
- **Exa Service** - Search functionality
- **Storyboard Service** - Generate video storyboards
- **Fal Service** - Image/video generation
- **HeyGen Service** - Avatar video generation
