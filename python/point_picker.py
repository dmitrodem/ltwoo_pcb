#!/usr/bin/env python3
"""
Interactive PCB Reference Point Picker
Tool for selecting reference points from PCB layer images for alignment and transformation.
"""

import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
import click
import sys
import os

@click.command()
@click.argument('image_path', type=click.Path(exists=True, dir_okay=False))
@click.option('--output', '-o', type=click.Path(), help='Output file for points (default: <image>_points.txt)')
def main(image_path, output):
    """
    Interactive tool to pick reference points from an image.
    
    IMAGE_PATH: Path to the image file (JPEG, PNG, etc.)
    """
    # Initialize list to store the clicked points and their plot objects
    clicked_points = []
    point_plots = []  # Store references to the plot objects for removal

    # 1. Load the image from the provided path
    try:
        img = Image.open(image_path)
        img_array = np.array(img)
        print(f"Successfully loaded image: {image_path}")
        print(f"Image dimensions: {img_array.shape[1]}x{img_array.shape[0]} pixels")
    except Exception as e:
        print(f"Error loading image: {e}")
        sys.exit(1)

    # 2. Create a figure and display the image
    fig, ax = plt.subplots(figsize=(12, 8))
    ax.imshow(img_array)
    ax.set_title('Click left mouse button to select points.\nRight-click to finish.\nCtrl+Scroll to zoom.\nBackspace: Undo last point.')
    plt.tight_layout()

    # Store original view limits for reset functionality
    original_xlim = ax.get_xlim()
    original_ylim = ax.get_ylim()

    # Define the zoom event handler
    def onscroll(event):
        """Handle zoom with Ctrl+Mouse scroll"""
        if event.inaxes != ax:
            return
        
        # Check if Ctrl key is pressed
        if event.key and 'control' in event.key.lower():
            # Get the current cursor position in data coordinates
            x, y = event.xdata, event.ydata
            
            # Define zoom factor
            zoom_factor = 1.2
            
            if event.button == 'up':
                # Zoom in
                scale_factor = 1 / zoom_factor
            elif event.button == 'down':
                # Zoom out
                scale_factor = zoom_factor
            else:
                return
            
            # Get current limits
            xlim = ax.get_xlim()
            ylim = ax.get_ylim()
            
            # Calculate new limits centered on cursor position
            new_width = (xlim[1] - xlim[0]) * scale_factor
            new_height = (ylim[1] - ylim[0]) * scale_factor
            
            new_xlim = [x - (x - xlim[0]) * scale_factor, 
                       x + (xlim[1] - x) * scale_factor]
            new_ylim = [y - (y - ylim[0]) * scale_factor,
                       y + (ylim[1] - y) * scale_factor]
            
            # Set new limits
            ax.set_xlim(new_xlim)
            ax.set_ylim(new_ylim)
            fig.canvas.draw()
            
            print(f"Zoomed {'in' if event.button == 'up' else 'out'} around ({x:.1f}, {y:.1f})")

    # Function to remove the last point
    def remove_last_point():
        """Remove the most recently selected point"""
        if clicked_points:
            # Remove the point from the lists
            removed_point = clicked_points.pop()
            removed_plot = point_plots.pop()
            
            # Remove the plot object from the axes
            removed_plot.remove()
            
            # Redraw the canvas
            fig.canvas.draw()
            
            print(f"Removed point at: x={removed_point[0]:.2f}, y={removed_point[1]:.2f}")
            print(f"Remaining points: {len(clicked_points)}")
        else:
            print("No points to remove.")

    # Define the click event handler
    def onclick(event):
        """Handle mouse clicks for point selection"""
        # Check if the click was inside the axes and was a left click
        if event.inaxes is not None and event.button == 1:
            # Print the coordinates of the click
            print(f'Clicked at: x={event.xdata:.2f}, y={event.ydata:.2f}')
            
            # Store the coordinates
            clicked_points.append((event.xdata, event.ydata))
            
            # Plot a small red circle at the click location and store the plot object
            plot_obj = ax.plot(event.xdata, event.ydata, 'ro', markersize=5)[0]
            point_plots.append(plot_obj)
            
            fig.canvas.draw()  # Redraw the figure to show the new point
            print(f"Total points selected: {len(clicked_points)}")

        # Check for a right click or middle click to finish
        elif event.inaxes is not None and (event.button == 3 or event.button == 2):
            print("Selection finished. Points saved.")
            plt.close(fig)  # Close the figure to exit the interactive mode

    # Define key press event handler for additional controls
    def onkey(event):
        """Handle keyboard events"""
        if event.inaxes != ax:
            return
        
        if event.key == 'r' or event.key == 'R':
            # Reset view with 'r' key
            ax.set_xlim(original_xlim)
            ax.set_ylim(original_ylim)
            fig.canvas.draw()
            print("View reset to original")
        elif event.key == 'escape':
            # Close with Escape key
            plt.close(fig)
            print("Selection cancelled.")
        elif event.key == 'backspace':
            # Remove last point with Backspace key
            remove_last_point()

    # 3. Connect all event handlers
    click_cid = fig.canvas.mpl_connect('button_press_event', onclick)
    scroll_cid = fig.canvas.mpl_connect('scroll_event', onscroll)
    key_cid = fig.canvas.mpl_connect('key_press_event', onkey)

    # 4. Show the plot and wait for the user to click
    print("\n--- Interactive Mode Started ---")
    print("Left-click: Select a point")
    print("Right-click: Finish selection and save points")
    print("Ctrl+Scroll: Zoom in/out (centered on cursor)")
    print("Backspace: Undo last point")
    print("R key: Reset zoom to original view")
    print("Escape key: Cancel selection")
    plt.show()

    # 5. After the plot is closed, the code continues here.
    if clicked_points:
        # Convert the list of points to a NumPy array for easier use later.
        selected_points = np.array(clicked_points)
        print(f"\nSelected {len(selected_points)} points:")
        print("Format: [x, y]")
        for i, point in enumerate(selected_points, 1):
            print(f"Point {i}: [{point[0]:.2f}, {point[1]:.2f}]")
        
        # Determine output filename
        if not output:
            base_name = os.path.splitext(image_path)[0]
            output_file = f"{base_name}_points.txt"
        else:
            output_file = output
        
        # Save points to a file for later use
        np.savetxt(output_file, selected_points, fmt='%.6f', header='x y')
        print(f"\nPoints saved to: {output_file}")
        
        return selected_points
    else:
        print("\nNo points were selected.")
        return np.array([])

if __name__ == '__main__':
    main()