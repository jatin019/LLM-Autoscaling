# Architecture Diagram Guide for Research Papers

This guide explains how to generate a clean, research-paper-ready architecture diagram from the PlantUML file.

## Files Available

1. **`architecture.puml`** - Main architecture diagram (recommended for research papers)
2. **`architecture_simple.puml`** - Simplified version (minimal details)

## Generating the Diagram

### Option 1: Online PlantUML Server (Easiest)

1. Open [PlantUML Web Server](http://www.plantuml.com/plantuml/uml/)
2. Copy the contents of `architecture.puml`
3. Paste into the editor
4. Click "Submit" to render
5. Download as PNG or SVG

### Option 2: VS Code Extension

1. Install "PlantUML" extension in VS Code
2. Open `architecture.puml`
3. Press `Alt+D` (or right-click → "Preview PlantUML")
4. Right-click on preview → "Export Current Diagram"
5. Choose PNG or SVG format

### Option 3: Command Line (PlantUML)

```bash
# Install PlantUML (Java required)
# Windows: Download from http://plantuml.com/download
# Linux: sudo apt-get install plantuml
# Mac: brew install plantuml

# Generate PNG
plantuml architecture.puml

# Generate SVG (vector, better quality)
plantuml -tsvg architecture.puml

# Generate PDF (high quality for papers)
plantuml -tpdf architecture.puml
```

### Option 4: Docker

```bash
docker run --rm -v $(pwd):/work plantuml/plantuml architecture.puml
```

## Diagram Features

### Main Components
- **Clients**: Load generators and external users
- **API Service**: FastAPI service (Port 8000)
- **API Pods**: 1-8 replicas (HPA autoscaled)
- **Redis Queue**: Message queue and metrics storage
- **Worker Pods**: 1-5 replicas (KEDA autoscaled)
- **HPA**: CPU-based autoscaler (40% target)
- **KEDA**: Queue-based autoscaler (20 items target)

### Key Highlights
- **Dual Autoscaling**: Shows both HPA and KEDA working together
- **Clear Data Flow**: Request flow from clients to workers
- **Autoscaling Feedback**: Shows how metrics drive scaling decisions
- **Research-Paper Ready**: Clean, professional layout

## Customization for Research Papers

### Adjusting Size

Edit the PlantUML file to change diagram size:

```plantuml
skinparam defaultFontSize 10  ' Smaller text
skinparam Padding 5            ' Tighter spacing
```

### Changing Colors

Modify the color scheme:

```plantuml
skinparam rectangle {
    BackgroundColor<<api>> #C8E6C9  ' Change API color
    BackgroundColor<<queue>> #FFE0B2  ' Change Queue color
}
```

### Removing Notes

For a cleaner diagram, comment out or remove the `note` sections:

```plantuml
' note right of HPA
'   ...
' end note
```

## Recommended Settings for Research Papers

### High-Quality Export
- **Format**: SVG or PDF (vector graphics, scalable)
- **Resolution**: 300 DPI minimum for print
- **Size**: Fit to page width (typically 6-7 inches)

### For LaTeX Papers
1. Generate SVG or PDF
2. Include in LaTeX:
```latex
\begin{figure}[h]
    \centering
    \includegraphics[width=\textwidth]{architecture.pdf}
    \caption{LLM Inference Autoscaling System Architecture}
    \label{fig:architecture}
\end{figure}
```

### For Word Documents
1. Generate PNG (300 DPI) or PDF
2. Insert as image
3. Caption: "Figure 1: LLM Inference Autoscaling System Architecture"

## Diagram Description for Papers

### Short Description (1-2 sentences)
"The system architecture consists of an API layer (HPA-autoscaled based on CPU utilization), a Redis message queue, and a worker layer (KEDA-autoscaled based on queue length), enabling hybrid CPU and queue-based autoscaling."

### Detailed Description (Paragraph)
"The architecture implements a dual autoscaling approach: the API layer uses HPA to scale 1-8 replicas based on CPU utilization (40% target), while the worker layer uses KEDA to scale 1-5 replicas based on Redis queue length (20 items target). Clients send inference requests to the API service, which enqueues jobs to Redis. Worker pods dequeue and process jobs, updating metrics in Redis. Both autoscalers monitor their respective metrics and adjust replica counts dynamically."

## Troubleshooting

### Overlapping Elements
- Use `left to right direction` or `top to bottom direction`
- Increase `Padding` value
- Simplify the diagram (use `architecture_simple.puml`)

### Rendering Issues
- Ensure Java is installed (required for PlantUML)
- Check PlantUML syntax
- Try online server as alternative

### Quality Issues
- Use SVG format for best quality
- Increase resolution for print
- Use vector formats (SVG, PDF) instead of raster (PNG)

## Alternative: Simplified Version

If the main diagram is too complex, use `architecture_simple.puml`:
- Fewer components
- Minimal text
- Focus on core concept
- Better for presentations

## References

- PlantUML Documentation: http://plantuml.com/
- PlantUML Language Reference: http://plantuml.com/guide
- Online Server: http://www.plantuml.com/plantuml/uml/

