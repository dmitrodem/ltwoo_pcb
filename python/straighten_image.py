import numpy as np
import cv2
import matplotlib.pyplot as plt
from matplotlib.widgets import Button
import click
from matplotlib.patches import Rectangle
import os
from PyQt5.QtWidgets import QApplication, QFileDialog
from PyQt5.QtCore import QTimer
import sys

class ImageStraightener:
    def __init__(self, image_path):
        self.image = cv2.imread(image_path)
        if self.image is None:
            raise ValueError("Could not load image from path:", image_path)
        
        self.original_image = self.image.copy()
        self.image = cv2.cvtColor(self.image, cv2.COLOR_BGR2RGB)
        self.points = []
        self.fig, self.ax = plt.subplots(figsize=(10, 8))
        plt.subplots_adjust(bottom=0.2)
        
        # Display the image (use nearest neighbor interpolation for faster rendering)
        self.img_display = self.ax.imshow(self.image, interpolation='nearest')
        self.ax.set_title('Click two points to define a reference line. Drag points to adjust. Use mouse wheel to zoom.')
        
        # Initialize zoom variables
        self.xlim = self.ax.get_xlim()
        self.ylim = self.ax.get_ylim()
        
        # Connect mouse events
        self.fig.canvas.mpl_connect('button_press_event', self.on_click)
        self.fig.canvas.mpl_connect('button_release_event', self.on_release)
        self.fig.canvas.mpl_connect('motion_notify_event', self.on_motion)
        self.fig.canvas.mpl_connect('scroll_event', self.on_scroll)
        
        # Add buttons
        self.ax_confirm = plt.axes([0.7, 0.05, 0.2, 0.075])
        self.ax_reset = plt.axes([0.1, 0.05, 0.2, 0.075])
        self.ax_reset_zoom = plt.axes([0.4, 0.05, 0.2, 0.075])
        
        self.btn_confirm = Button(self.ax_confirm, 'Straighten')
        self.btn_reset = Button(self.ax_reset, 'Reset Points')
        self.btn_reset_zoom = Button(self.ax_reset_zoom, 'Reset Zoom')
        
        self.btn_confirm.on_clicked(self.straighten_image)
        self.btn_reset.on_clicked(self.reset_points)
        self.btn_reset_zoom.on_clicked(self.reset_zoom)
        
        # Initialize line object and point markers - use blitting for faster updates
        self.line, = self.ax.plot([], [], 'r-', linewidth=2, animated=True)
        self.point_markers, = self.ax.plot([], [], 'ro', markersize=8, animated=True)
        
        # Add zoom rectangle
        self.zoom_rect = Rectangle((0, 0), 0, 0, fill=False, edgecolor='white', linewidth=1, animated=True)
        self.ax.add_patch(self.zoom_rect)
        self.zoom_rect.set_visible(False)
        
        # Dragging state variables
        self.dragging = False
        self.drag_index = None
        self.zooming = False
        self.zoom_start = None
        
        # Store the straightened image
        self.straightened_image = None
        
        # PyQt application handling
        self.qt_app = None
        self._init_qt_app()
        
        # Setup for blitting (faster rendering)
        self.background = None
        self.setup_blitting()
        
    def setup_blitting(self):
        """Set up blitting for faster rendering of moving objects"""
        # Draw the static background
        self.fig.canvas.draw()
        self.background = self.fig.canvas.copy_from_bbox(self.ax.bbox)
        
        # Draw the animated artists
        self.ax.draw_artist(self.line)
        self.ax.draw_artist(self.point_markers)
        self.ax.draw_artist(self.zoom_rect)
        
        # Update the screen
        self.fig.canvas.blit(self.ax.bbox)
        
    def _init_qt_app(self):
        """Initialize PyQt application in a separate thread"""
        if QApplication.instance() is None:
            self.qt_app = QApplication(sys.argv)
        else:
            self.qt_app = QApplication.instance()
        
    def on_click(self, event):
        if event.inaxes != self.ax:
            return
        
        if event.button == 1:  # Left click
            # Check if we're clicking near an existing point
            if len(self.points) > 0:
                for i, point in enumerate(self.points):
                    dx = event.xdata - point[0]
                    dy = event.ydata - point[1]
                    distance = np.sqrt(dx**2 + dy**2)
                    
                    # If click is near a point, start dragging
                    if distance < 10:  # Pixel threshold for point selection
                        self.dragging = True
                        self.drag_index = i
                        return
                
            # If not near a point, add a new point if we have less than 2
            if len(self.points) < 2:
                self.points.append((event.xdata, event.ydata))
                self.update_display()
        
        elif event.button == 3:  # Right click to start zoom rectangle
            self.zooming = True
            self.zoom_start = (event.xdata, event.ydata)
            self.zoom_rect.set_visible(True)
            
    def on_release(self, event):
        self.dragging = False
        self.drag_index = None
        self.zooming = False
        self.zoom_rect.set_visible(False)
        # Restore the background after interaction
        self.setup_blitting()
        
    def on_motion(self, event):
        if event.inaxes != self.ax:
            return
            
        if self.dragging and self.drag_index is not None:
            # Update the point position
            self.points[self.drag_index] = (event.xdata, event.ydata)
            
            # Use blitting for faster updates
            if self.background is not None:
                # Restore the background
                self.fig.canvas.restore_region(self.background)
                
                # Update the line and points
                if len(self.points) == 2:
                    self.line.set_data([p[0] for p in self.points], [p[1] for p in self.points])
                    self.ax.draw_artist(self.line)
                
                # Update point markers
                self.point_markers.set_data([p[0] for p in self.points], [p[1] for p in self.points])
                self.ax.draw_artist(self.point_markers)
                
                # Blit the updated regions
                self.fig.canvas.blit(self.ax.bbox)
            
        elif self.zooming and self.zoom_start:
            x1, y1 = self.zoom_start
            x2, y2 = event.xdata, event.ydata
            
            # Update zoom rectangle
            self.zoom_rect.set_x(min(x1, x2))
            self.zoom_rect.set_y(min(y1, y2))
            self.zoom_rect.set_width(abs(x2 - x1))
            self.zoom_rect.set_height(abs(y2 - y1))
            
            # Use blitting for faster updates
            if self.background is not None:
                self.fig.canvas.restore_region(self.background)
                self.ax.draw_artist(self.zoom_rect)
                self.fig.canvas.blit(self.ax.bbox)
            
    def on_scroll(self, event):
        if event.inaxes != self.ax:
            return
            
        # Get the current x and y limits
        cur_xlim = self.ax.get_xlim()
        cur_ylim = self.ax.get_ylim()
        
        # Get event position
        xdata = event.xdata
        ydata = event.ydata
        
        if event.button == 'up':
            # Zoom in
            scale_factor = 0.5
        elif event.button == 'down':
            # Zoom out
            scale_factor = 2
        else:
            # Something else
            scale_factor = 1
            
        # Calculate new limits
        new_width = (cur_xlim[1] - cur_xlim[0]) * scale_factor
        new_height = (cur_ylim[1] - cur_ylim[0]) * scale_factor
        
        # Calculate new limits centered on mouse position
        relx = (cur_xlim[1] - xdata) / (cur_xlim[1] - cur_xlim[0])
        rely = (cur_ylim[1] - ydata) / (cur_ylim[1] - cur_ylim[0])
        
        new_xlim = [xdata - new_width * (1 - relx), xdata + new_width * relx]
        new_ylim = [ydata - new_height * (1 - rely), ydata + new_height * rely]
        
        # Apply new limits
        self.ax.set_xlim(new_xlim)
        self.ax.set_ylim(new_ylim)
        
        # Update the background for blitting
        self.fig.canvas.draw()
        self.background = self.fig.canvas.copy_from_bbox(self.ax.bbox)
        
        # Redraw the points and line
        self.update_display()
        
    def update_display(self):
        if len(self.points) > 0:
            x_vals = [p[0] for p in self.points]
            y_vals = [p[1] for p in self.points]
            
            # Update line
            if len(self.points) == 2:
                self.line.set_data(x_vals, y_vals)
            else:
                self.line.set_data([], [])
                
            # Update point markers
            self.point_markers.set_data(x_vals, y_vals)
            
        # Use blitting for faster updates
        if self.background is not None:
            self.fig.canvas.restore_region(self.background)
            
            if len(self.points) >= 2:
                self.ax.draw_artist(self.line)
            self.ax.draw_artist(self.point_markers)
            
            self.fig.canvas.blit(self.ax.bbox)
        else:
            self.fig.canvas.draw()
            
    def straighten_image(self, event):
        if len(self.points) != 2:
            print("Please select exactly two points")
            return
            
        # Calculate the angle of the line
        dx = self.points[1][0] - self.points[0][0]
        dy = self.points[1][1] - self.points[0][1]
        angle_rad = np.arctan2(dy, dx)
        angle_deg = np.degrees(angle_rad)
        
        # Rotate the image to make the line horizontal
        center = (self.original_image.shape[1] // 2, self.original_image.shape[0] // 2)
        rotation_matrix = cv2.getRotationMatrix2D(center, angle_deg, 1.0)
        
        # Calculate new image dimensions
        cos = np.abs(rotation_matrix[0, 0])
        sin = np.abs(rotation_matrix[0, 1])
        new_width = int((self.original_image.shape[0] * sin) + (self.original_image.shape[1] * cos))
        new_height = int((self.original_image.shape[0] * cos) + (self.original_image.shape[1] * sin))
        
        # Adjust the rotation matrix to account for translation
        rotation_matrix[0, 2] += (new_width / 2) - center[0]
        rotation_matrix[1, 2] += (new_height / 2) - center[1]
        
        # Perform the rotation (using original BGR image)
        self.straightened_image = cv2.warpAffine(
            self.original_image, rotation_matrix, (new_width, new_height), 
            flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, 
            borderValue=(255, 255, 255)
        )
        
        # Display the result in a new window with save button
        self.show_result()
        
    def show_result(self):
        # Create a new figure for the result
        self.result_fig, result_ax = plt.subplots(figsize=(10, 8))
        self.result_fig.subplots_adjust(bottom=0.15)
        
        # Convert BGR to RGB for display
        display_image = cv2.cvtColor(self.straightened_image, cv2.COLOR_BGR2RGB)
        result_ax.imshow(display_image, interpolation='nearest')
        result_ax.set_title('Straightened Image')
        result_ax.axis('off')
        
        # Add save button
        ax_save = plt.axes([0.4, 0.05, 0.2, 0.075])
        self.btn_save = Button(ax_save, 'Save Image')
        self.btn_save.on_clicked(self.save_image)
        
        plt.show()
        
    def save_image(self, event):
        if self.straightened_image is None:
            print("No image to save")
            return
            
        # Use a timer to show the file dialog after the current event processing is complete
        QTimer.singleShot(100, self._show_save_dialog)
        
    def _show_save_dialog(self):
        """Show the save file dialog (called from the Qt event loop)"""
        file_path, _ = QFileDialog.getSaveFileName(
            None,
            "Save straightened image",
            os.path.expanduser("~"),
            "JPEG files (*.jpg);;PNG files (*.png);;All files (*)"
        )
        
        if file_path:
            # Save the image
            success = cv2.imwrite(file_path, self.straightened_image)
            if success:
                print(f"Image saved successfully to {file_path}")
            else:
                print("Failed to save image")
        
    def reset_points(self, event):
        self.points = []
        self.update_display()
        
    def reset_zoom(self, event):
        self.ax.set_xlim(self.xlim)
        self.ax.set_ylim(self.ylim)
        self.fig.canvas.draw()
        self.background = self.fig.canvas.copy_from_bbox(self.ax.bbox)
        self.update_display()
        
    def show(self):
        plt.show()

@click.command()
@click.argument('image_path', type=click.Path(exists=True))
def main(image_path):
    """
    Image Straightening Tool
    
    Load an image, select two points to define a reference line,
    and transform the image so that the selected line becomes horizontal.
    
    IMAGE_PATH: Path to the input image file
    """
    try:
        straightener = ImageStraightener(image_path)
        straightener.show()
    except ValueError as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    main()