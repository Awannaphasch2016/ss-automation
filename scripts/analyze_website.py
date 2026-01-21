"""
Website Analysis Script - Analyzes design patterns, animations, and customer journey
"""
from playwright.sync_api import sync_playwright
import json
import os

def analyze_website(url: str, output_dir: str = "/tmp/website_analysis"):
    """Analyze a website's design, structure, and customer journey"""

    os.makedirs(output_dir, exist_ok=True)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            device_scale_factor=2
        )
        page = context.new_page()

        # Collect console messages and network requests
        console_logs = []
        network_requests = []

        page.on("console", lambda msg: console_logs.append({
            "type": msg.type,
            "text": msg.text
        }))

        page.on("request", lambda req: network_requests.append({
            "url": req.url,
            "resource_type": req.resource_type
        }))

        print(f"Navigating to {url}...")
        page.goto(url, wait_until="networkidle", timeout=60000)
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(3000)  # Wait for animations to settle

        # 1. Take full page screenshot
        print("Taking full page screenshot...")
        page.screenshot(path=f"{output_dir}/full_page.png", full_page=True)

        # 2. Take viewport screenshot (above the fold)
        page.screenshot(path=f"{output_dir}/above_fold.png")

        # 3. Extract page metadata and structure
        print("Extracting page structure...")

        analysis = page.evaluate("""() => {
            const result = {
                title: document.title,
                meta: {},
                colors: new Set(),
                fonts: new Set(),
                sections: [],
                ctas: [],
                animations: [],
                frameworks: [],
                images: [],
                links: []
            };

            // Meta tags
            document.querySelectorAll('meta').forEach(meta => {
                if (meta.name || meta.property) {
                    result.meta[meta.name || meta.property] = meta.content;
                }
            });

            // Detect frameworks from scripts and links
            document.querySelectorAll('script[src], link[href]').forEach(el => {
                const src = el.src || el.href || '';
                if (src.includes('webflow')) result.frameworks.push('Webflow');
                if (src.includes('framer')) result.frameworks.push('Framer');
                if (src.includes('wix')) result.frameworks.push('Wix');
                if (src.includes('squarespace')) result.frameworks.push('Squarespace');
                if (src.includes('react')) result.frameworks.push('React');
                if (src.includes('vue')) result.frameworks.push('Vue');
                if (src.includes('next')) result.frameworks.push('Next.js');
                if (src.includes('gatsby')) result.frameworks.push('Gatsby');
                if (src.includes('gsap')) result.frameworks.push('GSAP');
                if (src.includes('locomotive')) result.frameworks.push('Locomotive Scroll');
                if (src.includes('lenis')) result.frameworks.push('Lenis');
                if (src.includes('swiper')) result.frameworks.push('Swiper');
            });

            // Check for Webflow specifically
            if (document.querySelector('html').classList.contains('w-mod-js') ||
                document.querySelector('[data-wf-domain]') ||
                document.querySelector('.w-webflow-badge')) {
                result.frameworks.push('Webflow');
            }

            // Check for Framer
            if (document.querySelector('[data-framer-component-type]') ||
                window.__framer_importFromPackage) {
                result.frameworks.push('Framer');
            }

            // Extract colors from computed styles
            const colorProps = ['color', 'background-color', 'border-color'];
            document.querySelectorAll('*').forEach(el => {
                const styles = window.getComputedStyle(el);
                colorProps.forEach(prop => {
                    const color = styles.getPropertyValue(prop);
                    if (color && color !== 'rgba(0, 0, 0, 0)' && color !== 'transparent') {
                        result.colors.add(color);
                    }
                });
            });

            // Extract fonts
            document.querySelectorAll('*').forEach(el => {
                const styles = window.getComputedStyle(el);
                const fontFamily = styles.getPropertyValue('font-family');
                if (fontFamily) {
                    result.fonts.add(fontFamily.split(',')[0].trim().replace(/['"]/g, ''));
                }
            });

            // Extract sections (semantic and div-based)
            const sectionSelectors = ['section', 'header', 'footer', 'main', 'article', '[class*="section"]', '[class*="hero"]', '[class*="cta"]'];
            sectionSelectors.forEach(selector => {
                document.querySelectorAll(selector).forEach((section, idx) => {
                    const rect = section.getBoundingClientRect();
                    if (rect.height > 50) {
                        result.sections.push({
                            tag: section.tagName.toLowerCase(),
                            class: section.className,
                            id: section.id,
                            height: Math.round(rect.height),
                            position: Math.round(rect.top + window.scrollY)
                        });
                    }
                });
            });

            // Extract CTAs (buttons, links with action words)
            const ctaKeywords = ['book', 'contact', 'get', 'start', 'schedule', 'call', 'free', 'download', 'sign', 'join', 'buy', 'shop', 'learn'];
            document.querySelectorAll('a, button').forEach(el => {
                const text = el.textContent.toLowerCase().trim();
                const href = el.href || '';
                if (ctaKeywords.some(kw => text.includes(kw)) || el.tagName === 'BUTTON') {
                    result.ctas.push({
                        tag: el.tagName.toLowerCase(),
                        text: el.textContent.trim().substring(0, 50),
                        href: href.substring(0, 100),
                        class: el.className
                    });
                }
            });

            // Detect animations
            document.querySelectorAll('*').forEach(el => {
                const styles = window.getComputedStyle(el);
                const animation = styles.getPropertyValue('animation');
                const transition = styles.getPropertyValue('transition');
                const transform = styles.getPropertyValue('transform');

                if (animation && animation !== 'none') {
                    result.animations.push({type: 'animation', value: animation.substring(0, 100)});
                }
                if (transition && transition !== 'all 0s ease 0s' && transition !== 'none') {
                    result.animations.push({type: 'transition', value: transition.substring(0, 100)});
                }
            });

            // Extract images
            document.querySelectorAll('img').forEach(img => {
                if (img.src) {
                    result.images.push({
                        src: img.src.substring(0, 200),
                        alt: img.alt,
                        width: img.naturalWidth,
                        height: img.naturalHeight
                    });
                }
            });

            // Navigation links
            document.querySelectorAll('nav a, header a').forEach(link => {
                result.links.push({
                    text: link.textContent.trim(),
                    href: link.href
                });
            });

            // Convert Sets to Arrays for JSON
            result.colors = [...result.colors].slice(0, 20);
            result.fonts = [...result.fonts];
            result.frameworks = [...new Set(result.frameworks)];
            result.animations = result.animations.slice(0, 20);

            return result;
        }""")

        # 4. Scroll through page and capture sections
        print("Scrolling through page to capture sections...")

        # Get page height
        page_height = page.evaluate("() => document.body.scrollHeight")
        viewport_height = 1080
        scroll_positions = []

        # Scroll to different positions and take screenshots
        for i, scroll_y in enumerate(range(0, int(page_height), viewport_height)):
            page.evaluate(f"window.scrollTo(0, {scroll_y})")
            page.wait_for_timeout(500)  # Wait for scroll animations
            page.screenshot(path=f"{output_dir}/scroll_{i}.png")
            scroll_positions.append(scroll_y)

        # 5. Check for scroll-triggered animations
        print("Checking for scroll animations...")
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(500)

        # Scroll slowly to detect animations
        scroll_animation_data = page.evaluate("""() => {
            const animatedElements = [];

            // Check for elements with data-aos, data-scroll, etc.
            const animationAttrs = ['data-aos', 'data-scroll', 'data-animate', 'data-sal'];
            animationAttrs.forEach(attr => {
                document.querySelectorAll(`[${attr}]`).forEach(el => {
                    animatedElements.push({
                        attribute: attr,
                        value: el.getAttribute(attr),
                        class: el.className
                    });
                });
            });

            // Check for Intersection Observer targets (common animation pattern)
            const observedClasses = [];
            document.querySelectorAll('[class*="fade"], [class*="slide"], [class*="reveal"], [class*="animate"]').forEach(el => {
                observedClasses.push(el.className);
            });

            return {
                animatedElements: animatedElements.slice(0, 20),
                observedClasses: observedClasses.slice(0, 20)
            };
        }""")

        analysis['scroll_animations'] = scroll_animation_data

        # 6. Extract typography details
        print("Extracting typography...")
        typography = page.evaluate("""() => {
            const headings = [];
            ['h1', 'h2', 'h3', 'h4', 'h5', 'h6'].forEach(tag => {
                document.querySelectorAll(tag).forEach(el => {
                    const styles = window.getComputedStyle(el);
                    headings.push({
                        tag: tag,
                        text: el.textContent.trim().substring(0, 100),
                        fontSize: styles.fontSize,
                        fontWeight: styles.fontWeight,
                        fontFamily: styles.fontFamily.split(',')[0].trim(),
                        lineHeight: styles.lineHeight,
                        letterSpacing: styles.letterSpacing
                    });
                });
            });

            // Body text
            const bodyStyles = window.getComputedStyle(document.body);
            const paragraphs = document.querySelectorAll('p');
            let bodyText = null;
            if (paragraphs.length > 0) {
                const pStyles = window.getComputedStyle(paragraphs[0]);
                bodyText = {
                    fontSize: pStyles.fontSize,
                    fontWeight: pStyles.fontWeight,
                    fontFamily: pStyles.fontFamily.split(',')[0].trim(),
                    lineHeight: pStyles.lineHeight
                };
            }

            return { headings: headings.slice(0, 10), bodyText };
        }""")

        analysis['typography'] = typography

        # 7. Extract color palette (refined)
        print("Extracting color palette...")
        color_palette = page.evaluate("""() => {
            const colors = {
                primary: null,
                secondary: null,
                accent: null,
                background: null,
                text: null,
                allColors: []
            };

            // Get body background
            colors.background = window.getComputedStyle(document.body).backgroundColor;
            colors.text = window.getComputedStyle(document.body).color;

            // Find prominent colors from buttons and links
            const buttons = document.querySelectorAll('button, a[class*="btn"], a[class*="button"], [class*="cta"]');
            buttons.forEach(btn => {
                const styles = window.getComputedStyle(btn);
                const bg = styles.backgroundColor;
                if (bg && bg !== 'rgba(0, 0, 0, 0)' && bg !== 'transparent') {
                    if (!colors.primary) colors.primary = bg;
                    else if (!colors.secondary && bg !== colors.primary) colors.secondary = bg;
                }
            });

            // Find accent colors from highlighted elements
            document.querySelectorAll('[class*="accent"], [class*="highlight"], mark').forEach(el => {
                const styles = window.getComputedStyle(el);
                const bg = styles.backgroundColor;
                const color = styles.color;
                if (bg && bg !== 'rgba(0, 0, 0, 0)') colors.accent = bg;
                else if (color) colors.accent = color;
            });

            return colors;
        }""")

        analysis['color_palette'] = color_palette

        # 8. Mobile responsiveness check
        print("Checking mobile view...")
        context_mobile = browser.new_context(
            viewport={'width': 375, 'height': 812},
            device_scale_factor=2,
            is_mobile=True
        )
        page_mobile = context_mobile.new_page()
        page_mobile.goto(url, wait_until="networkidle", timeout=60000)
        page_mobile.wait_for_timeout(2000)
        page_mobile.screenshot(path=f"{output_dir}/mobile_view.png", full_page=True)
        context_mobile.close()

        # Save analysis
        with open(f"{output_dir}/analysis.json", 'w') as f:
            json.dump(analysis, f, indent=2, default=str)

        print(f"\nAnalysis complete! Results saved to {output_dir}")
        print(f"\nKey Findings:")
        print(f"- Title: {analysis['title']}")
        print(f"- Frameworks detected: {analysis['frameworks']}")
        print(f"- Fonts: {analysis['fonts'][:5]}")
        print(f"- Number of sections: {len(analysis['sections'])}")
        print(f"- Number of CTAs: {len(analysis['ctas'])}")
        print(f"- Typography headings: {len(analysis['typography']['headings'])}")

        browser.close()

        return analysis

if __name__ == "__main__":
    import sys
    url = sys.argv[1] if len(sys.argv) > 1 else "https://jousefmurad.com"
    output_dir = sys.argv[2] if len(sys.argv) > 2 else "/tmp/jousefmurad_analysis"
    analyze_website(url, output_dir)
