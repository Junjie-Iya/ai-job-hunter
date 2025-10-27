"""Bounding box visualization utilities for web scraping"""
from typing import Optional
from playwright.async_api import Page, ElementHandle


class BBoxVisualizer:
    """Add visual bounding boxes to web elements for debugging"""

    # CSS for bbox overlay
    BBOX_STYLE = """
        position: absolute;
        border: 3px solid #FF0000;
        background-color: rgba(255, 0, 0, 0.1);
        pointer-events: none;
        z-index: 999999;
        box-sizing: border-box;
    """

    LABEL_STYLE = """
        position: absolute;
        background-color: #FF0000;
        color: white;
        padding: 2px 6px;
        font-size: 12px;
        font-family: monospace;
        z-index: 1000000;
        white-space: nowrap;
    """

    @staticmethod
    async def add_bbox(
        page: Page,
        element: ElementHandle,
        label: str,
        color: str = "#FF0000",
        duration: int = 2000,
    ) -> None:
        """Add bounding box overlay to element

        Args:
            page: Playwright page object
            element: Element to highlight
            label: Label text to display
            color: Border and label color (hex)
            duration: Duration in milliseconds (0 for permanent)
        """
        await page.evaluate(
            """
            ({element, label, color, duration, bboxStyle, labelStyle}) => {
                const rect = element.getBoundingClientRect();

                // Create bbox overlay
                const bbox = document.createElement('div');
                bbox.style.cssText = bboxStyle;
                bbox.style.left = rect.left + window.scrollX + 'px';
                bbox.style.top = rect.top + window.scrollY + 'px';
                bbox.style.width = rect.width + 'px';
                bbox.style.height = rect.height + 'px';
                bbox.style.borderColor = color;
                bbox.style.backgroundColor = color + '1A';  // 10% opacity
                bbox.className = 'agent-bbox';

                // Create label
                const labelDiv = document.createElement('div');
                labelDiv.style.cssText = labelStyle;
                labelDiv.style.left = rect.left + window.scrollX + 'px';
                labelDiv.style.top = (rect.top + window.scrollY - 22) + 'px';
                labelDiv.style.backgroundColor = color;
                labelDiv.textContent = label;
                labelDiv.className = 'agent-bbox-label';

                // Add to page
                document.body.appendChild(bbox);
                document.body.appendChild(labelDiv);

                // Remove after duration
                if (duration > 0) {
                    setTimeout(() => {
                        bbox.remove();
                        labelDiv.remove();
                    }, duration);
                }
            }
            """,
            {
                "element": element,
                "label": label,
                "color": color,
                "duration": duration,
                "bboxStyle": BBoxVisualizer.BBOX_STYLE,
                "labelStyle": BBoxVisualizer.LABEL_STYLE,
            },
        )

    @staticmethod
    async def clear_all_bboxes(page: Page) -> None:
        """Remove all bbox overlays from page

        Args:
            page: Playwright page object
        """
        await page.evaluate("""
            () => {
                document.querySelectorAll('.agent-bbox, .agent-bbox-label').forEach(el => el.remove());
            }
        """)

    @staticmethod
    async def highlight_and_click(
        page: Page,
        selector: str,
        label: str,
        color: str = "#00FF00",
        wait_before_click: int = 1000,
    ) -> None:
        """Highlight element then click it

        Args:
            page: Playwright page object
            selector: CSS selector for element
            label: Label for bbox
            color: Highlight color
            wait_before_click: Wait time in ms before clicking
        """
        element = await page.wait_for_selector(selector)
        if element:
            await BBoxVisualizer.add_bbox(page, element, label, color, wait_before_click)
            await page.wait_for_timeout(wait_before_click)
            await element.click()

    @staticmethod
    async def highlight_multiple(
        page: Page,
        elements: list,
        base_label: str,
        color: str = "#0088FF",
        duration: int = 3000,
    ) -> None:
        """Highlight multiple elements with numbered labels

        Args:
            page: Playwright page object
            elements: List of element handles
            base_label: Base label (will add numbers)
            color: Highlight color
            duration: Duration in ms
        """
        for idx, element in enumerate(elements, 1):
            await BBoxVisualizer.add_bbox(
                page, element, f"{base_label} {idx}", color, duration
            )
