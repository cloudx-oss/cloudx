import os
from pathlib import Path


def generate_version_badge(version: str) -> str:
    """
    Generate an SVG version badge with the given version string.
    
    Args:
        version (str): The version string to display on the badge
        
    Returns:
        str: SVG content as a string
    """
    svg_content = f"""<svg xmlns='http://www.w3.org/2000/svg' width='110' height='20'>
  <linearGradient id='b' x2='0' y2='100%'>
    <stop offset='0' stop-color='#bbb' stop-opacity='.1'/>
    <stop offset='1' stop-opacity='.1'/>
  </linearGradient>
  <mask id='a'>
    <rect width='110' height='20' rx='3' fill='#fff'/>
  </mask>
  <g mask='url(#a)'>
    <rect width='60' height='20' fill='#555'/>
    <rect x='60' width='50' height='20' fill='#4c1'/>
    <rect width='110' height='20' fill='url(#b)'/>
  </g>
  <g fill='#fff' text-anchor='middle'
     font-family='DejaVu Sans,Verdana,Geneva,sans-serif' font-size='11'>
    <text x='30' y='15' fill='#010101' fill-opacity='.3'>version</text>
    <text x='30' y='14'>version</text>
    <text x='85' y='15' fill='#010101' fill-opacity='.3'>{version}</text>
    <text x='85' y='14'>{version}</text>
  </g>
</svg>"""
    return svg_content


def save_version_badge(version: str, output_path: str = "VERSION-badge.svg") -> None:
    """
    Generate and save a version badge SVG file.
    
    Args:
        version (str): The version string to display on the badge
        output_path (str): Path where to save the SVG file (default: "VERSION-badge.svg")
    """
    svg_content = generate_version_badge(version)
    with open(output_path, 'w') as f:
        f.write(svg_content)


def update_version_badge():
    """Update the version badge SVG with the current version from VERSION file."""
    
    # Read version from VERSION file
    version_file = Path("VERSION")
    if not version_file.exists():
        print("ERROR: VERSION file not found!")
        return False
    
    try:
        version = version_file.read_text().strip()
        print(f"Current version: {version}")
    except Exception as e:
        print(f"ERROR reading VERSION file: {e}")
        return False
    
    # Generate and save the badge
    try:
        save_version_badge(version)
        print(f"Successfully updated VERSION-badge.svg with version {version}")
        return True
    except Exception as e:
        print(f"ERROR writing VERSION-badge.svg file: {e}")
        return False


def main():
    """Main entry point for the build script."""
    success = update_version_badge()
    if not success:
        exit(1)


if __name__ == '__main__':
    main()