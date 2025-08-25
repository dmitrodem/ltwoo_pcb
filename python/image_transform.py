#!/usr/bin/env python3
import numpy as np
import cv2
import click

@click.command()
@click.argument('source_points', type=click.Path(exists=True, dir_okay=False))
@click.argument('reference_points', type=click.Path(exists=True, dir_okay=False))
@click.argument('source_image', type=click.Path(exists=True, dir_okay=False))
@click.argument('reference_image', type=click.Path(exists=True, dir_okay=False))
@click.argument('output_image', type=click.Path(exists=False, dir_okay=False))
def main(source_points, reference_points,
         source_image, reference_image,
         output_image):

    # Load points
    a = np.loadtxt(source_points)  # Points from image to transform
    b = np.loadtxt(reference_points)  # Points to match to

    # Load image to transform
    src_img = cv2.imread(source_image)

    # Calculate homography matrix
    H, mask = cv2.findHomography(a, b, cv2.RANSAC)

    # Load reference image for output dimensions
    ref_img = cv2.imread(reference_image)

    # Apply transformation
    result = cv2.warpPerspective(src_img, H, (ref_img.shape[1], ref_img.shape[0]))

    # Save result
    cv2.imwrite(output_image, result)

if __name__ == "__main__":
    main()
