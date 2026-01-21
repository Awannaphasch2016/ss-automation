"""
Website Analysis Script v2 - Better timeout handling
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
            device_scale_factor=1  # Lower for faster screenshots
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
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(5000)  # Wait for initial content
        except Exception as e:
            print(f"Navigation warning: {e}")

        # 1. Take viewport screenshot (faster than full page)
        print("Taking viewport screenshot...")
        try:
            page.screenshot(path=f"{output_dir}/above_fold.png", timeout=60000)
        except Exception as e:
            print(f"Screenshot warning: {e}")

        # 2. Extract page metadata and structure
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
                if (src.includes('wordpress') || src.includes('wp-')) result.frameworks.push('WordPress');
                if (src.includes('elementor')) result.frameworks.push('Elementor');
                if (src.includes('shopify')) result.frameworks.push('Shopify');
            });

            // Check for specific platform markers
            if (document.querySelector('html').classList.contains('w-mod-js') ||
                document.querySelector('[data-wf-domain]') ||
                document.querySelector('.w-webflow-badge')) {
                result.frameworks.push('Webflow');
            }

            if (document.querySelector('[data-framer-component-type]')) {
                result.frameworks.push('Framer');
            }

            // Check for WordPress
            if (document.querySelector('link[href*="wp-"]') ||
                document.querySelector('script[src*="wp-"]') ||
                document.body.classList.toString().includes('wp-')) {
                result.frameworks.push('WordPress');
            }

            // Check for common page builders
            if (document.querySelector('[data-elementor-type]')) {
                result.frameworks.push('Elementor');
            }

            // Extract colors from computed styles (limited sample)
            const colorProps = ['color', 'background-color', 'border-color'];
            const sampleElements = document.querySelectorAll('body, header, footer, section, nav, h1, h2, h3, p, a, button');
            sampleElements.forEach(el => {
                const styles = window.getComputedStyle(el);
                colorProps.forEach(prop => {
                    const color = styles.getPropertyValue(prop);
                    if (color && color !== 'rgba(0, 0, 0, 0)' && color !== 'transparent') {
                        result.colors.add(color);
                    }
                });
            });

            // Extract fonts
            sampleElements.forEach(el => {
                const styles = window.getComputedStyle(el);
                const fontFamily = styles.getPropertyValue('font-family');
                if (fontFamily) {
                    result.fonts.add(fontFamily.split(',')[0].trim().replace(/['"]/g, ''));
                }
            });

            // Extract sections (semantic and div-based)
            const sectionSelectors = ['section', 'header', 'footer', 'main', 'article', '[class*="section"]', '[class*="hero"]', '[class*="cta"]'];
            sectionSelectors.forEach(selector => {
                try {
                    document.querySelectorAll(selector).forEach((section, idx) => {
                        const rect = section.getBoundingClientRect();
                        if (rect.height > 50) {
                            result.sections.push({
                                tag: section.tagName.toLowerCase(),
                                class: section.className.substring(0, 100),
                                id: section.id,
                                height: Math.round(rect.height),
                                position: Math.round(rect.top + window.scrollY)
                            });
                        }
                    });
                } catch(e) {}
            });

            // Extract CTAs (buttons, links with action words)
            const ctaKeywords = ['book', 'contact', 'get', 'start', 'schedule', 'call', 'free', 'download', 'sign', 'join', 'buy', 'shop', 'learn', 'jetzt', 'anfragen', 'kontakt', 'buchen', 'termin'];
            document.querySelectorAll('a, button').forEach(el => {
                const text = el.textContent.toLowerCase().trim();
                const href = el.href || '';
                if (ctaKeywords.some(kw => text.includes(kw)) || el.tagName === 'BUTTON') {
                    result.ctas.push({
                        tag: el.tagName.toLowerCase(),
                        text: el.textContent.trim().substring(0, 50),
                        href: href.substring(0, 100),
                        class: (el.className || '').substring(0, 100)
                    });
                }
            });

            // Detect animation libraries/attributes
            const animationAttrs = ['data-aos', 'data-scroll', 'data-animate', 'data-sal', 'data-wow', 'data-anime'];
            animationAttrs.forEach(attr => {
                const elements = document.querySelectorAll(`[${attr}]`);
                if (elements.length > 0) {
                    result.animations.push({type: attr, count: elements.length});
                }
            });

            // Check for CSS animation classes
            const animatedClasses = document.querySelectorAll('[class*="fade"], [class*="slide"], [class*="reveal"], [class*="animate"], [class*="motion"]');
            if (animatedClasses.length > 0) {
                result.animations.push({type: 'css-classes', count: animatedClasses.length});
            }

            // Extract images (first 20)
            let imgCount = 0;
            document.querySelectorAll('img').forEach(img => {
                if (img.src && imgCount < 20) {
                    result.images.push({
                        src: img.src.substring(0, 200),
                        alt: img.alt,
                        width: img.naturalWidth || img.width,
                        height: img.naturalHeight || img.height
                    });
                    imgCount++;
                }
            });

            // Navigation links
            document.querySelectorAll('nav a, header a').forEach(link => {
                result.links.push({
                    text: link.textContent.trim().substring(0, 50),
                    href: link.href
                });
            });

            // Convert Sets to Arrays for JSON
            result.colors = [...result.colors].slice(0, 15);
            result.fonts = [...result.fonts];
            result.frameworks = [...new Set(result.frameworks)];

            return result;
        }""")

        # 3. Extract typography details
        print("Extracting typography...")
        typography = page.evaluate("""() => {
            const headings = [];
            ['h1', 'h2', 'h3', 'h4'].forEach(tag => {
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

        # 4. Extract color palette
        print("Extracting color palette...")
        color_palette = page.evaluate("""() => {
            const colors = {
                primary: null,
                secondary: null,
                accent: null,
                background: null,
                text: null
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

            // Find header/nav colors
            const header = document.querySelector('header, nav');
            if (header) {
                const headerBg = window.getComputedStyle(header).backgroundColor;
                if (headerBg && headerBg !== 'rgba(0, 0, 0, 0)') {
                    colors.secondary = colors.secondary || headerBg;
                }
            }

            return colors;
        }""")

        analysis['color_palette'] = color_palette

        # 5. Scroll through page and capture key sections
        print("Scrolling through page...")
        scroll_screenshots = []
        try:
            page_height = page.evaluate("() => document.body.scrollHeight")
            viewport_height = 1080

            for i, scroll_y in enumerate(range(0, min(int(page_height), 5000), viewport_height)):
                page.evaluate(f"window.scrollTo(0, {scroll_y})")
                page.wait_for_timeout(300)
                try:
                    page.screenshot(path=f"{output_dir}/scroll_{i}.png", timeout=30000)
                    scroll_screenshots.append(scroll_y)
                except Exception as e:
                    print(f"Scroll screenshot {i} failed: {e}")

        except Exception as e:
            print(f"Scroll capture warning: {e}")

        analysis['scroll_positions_captured'] = scroll_screenshots

        # 6. Check mobile responsiveness
        print("Checking mobile view...")
        try:
            context_mobile = browser.new_context(
                viewport={'width': 375, 'height': 812},
                device_scale_factor=1,
                is_mobile=True
            )
            page_mobile = context_mobile.new_page()
            page_mobile.goto(url, wait_until="domcontentloaded", timeout=30000)
            page_mobile.wait_for_timeout(2000)
            page_mobile.screenshot(path=f"{output_dir}/mobile_view.png", timeout=30000)
            context_mobile.close()
        except Exception as e:
            print(f"Mobile check warning: {e}")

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
        print(f"- Animation systems: {analysis['animations']}")

        browser.close()

        return analysis

if __name__ == "__main__":
    import sys
    url = sys.argv[1] if len(sys.argv) > 1 else "https://www.automatisierungen.de/"
    output_dir = sys.argv[2] if len(sys.argv) > 2 else "/tmp/automatisierungen_analysis"
    analyze_website(url, output_dir)
