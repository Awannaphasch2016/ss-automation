/**
 * Instrumentation script for Layer 4 (Behavior) verification
 * Injected BEFORE page load via page.addInitScript()
 *
 * Captures:
 * - Event registry (all addEventListener calls)
 * - Scroll timeline (position over time)
 * - CSS animations and keyframes
 * - DOM mutations
 */

(function() {
  'use strict';

  // Mark instrumentation as loaded
  window.__instrumentationLoaded = true;
  window.__instrumentationVersion = '1.0.0';

  // ============================================
  // EVENT REGISTRY
  // Intercept all addEventListener calls
  // ============================================
  window.__eventRegistry = [];
  const originalAddEventListener = EventTarget.prototype.addEventListener;

  EventTarget.prototype.addEventListener = function(type, listener, options) {
    const target = this === window ? 'window'
                 : this === document ? 'document'
                 : this.tagName || this.constructor.name;

    window.__eventRegistry.push({
      target: target,
      id: this.id || null,
      className: this.className || null,
      type: type,
      options: typeof options === 'object' ? options : { capture: !!options },
      timestamp: performance.now()
    });

    return originalAddEventListener.call(this, type, listener, options);
  };

  // ============================================
  // SCROLL TIMELINE
  // Track scroll position over time (throttled)
  // ============================================
  window.__scrollTimeline = [];
  let lastScrollTime = 0;
  const SCROLL_THROTTLE_MS = 50;

  window.addEventListener('scroll', function() {
    const now = performance.now();
    if (now - lastScrollTime >= SCROLL_THROTTLE_MS) {
      window.__scrollTimeline.push({
        t: now,
        y: window.scrollY,
        maxY: document.documentElement.scrollHeight - window.innerHeight
      });
      lastScrollTime = now;
    }
  }, { passive: true });

  // ============================================
  // ANIMATION CAPTURE
  // Get running animations and keyframe definitions
  // ============================================
  window.__getAnimations = function() {
    const running = [];
    const keyframes = [];

    // Get running Web Animations
    try {
      const animations = document.getAnimations();
      for (const anim of animations) {
        running.push({
          name: anim.animationName || anim.id || 'unnamed',
          playState: anim.playState,
          currentTime: anim.currentTime,
          duration: anim.effect?.getTiming?.()?.duration || null,
          iterations: anim.effect?.getTiming?.()?.iterations || null,
          target: anim.effect?.target?.tagName || null,
          targetId: anim.effect?.target?.id || null,
          targetClass: anim.effect?.target?.className || null
        });
      }
    } catch (e) {
      console.warn('Could not get animations:', e);
    }

    // Get CSS @keyframes definitions
    try {
      for (const sheet of document.styleSheets) {
        try {
          for (const rule of sheet.cssRules || []) {
            if (rule.type === CSSRule.KEYFRAMES_RULE) {
              keyframes.push({
                name: rule.name,
                keyframeCount: rule.cssRules.length
              });
            }
          }
        } catch (e) {
          // Cross-origin stylesheets will throw
        }
      }
    } catch (e) {
      console.warn('Could not get keyframes:', e);
    }

    return { running, keyframes };
  };

  // ============================================
  // DOM MUTATION COUNTER
  // Track how many DOM changes occur
  // ============================================
  window.__domMutations = {
    added: 0,
    removed: 0,
    attributes: 0,
    characterData: 0
  };

  const mutationObserver = new MutationObserver(function(mutations) {
    for (const mutation of mutations) {
      if (mutation.type === 'childList') {
        window.__domMutations.added += mutation.addedNodes.length;
        window.__domMutations.removed += mutation.removedNodes.length;
      } else if (mutation.type === 'attributes') {
        window.__domMutations.attributes++;
      } else if (mutation.type === 'characterData') {
        window.__domMutations.characterData++;
      }
    }
  });

  // Start observing after DOM is ready
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', function() {
      mutationObserver.observe(document.body, {
        childList: true,
        attributes: true,
        characterData: true,
        subtree: true
      });
    });
  } else {
    mutationObserver.observe(document.body || document.documentElement, {
      childList: true,
      attributes: true,
      characterData: true,
      subtree: true
    });
  }

  // ============================================
  // INTERSECTION OBSERVER TRACKING
  // Track when elements enter/exit viewport
  // ============================================
  window.__intersectionEvents = [];

  window.__trackIntersections = function(selector) {
    const elements = document.querySelectorAll(selector);
    const observer = new IntersectionObserver(function(entries) {
      for (const entry of entries) {
        window.__intersectionEvents.push({
          t: performance.now(),
          target: entry.target.tagName,
          targetId: entry.target.id || null,
          isIntersecting: entry.isIntersecting,
          intersectionRatio: entry.intersectionRatio,
          scrollY: window.scrollY
        });
      }
    }, { threshold: [0, 0.25, 0.5, 0.75, 1.0] });

    elements.forEach(el => observer.observe(el));
    return elements.length;
  };

  // ============================================
  // COLLECT ALL TRACES
  // Aggregate all captured data
  // ============================================
  window.__collectTrace = function() {
    return {
      timestamp: new Date().toISOString(),
      url: window.location.href,
      viewport: {
        width: window.innerWidth,
        height: window.innerHeight
      },
      pageHeight: document.documentElement.scrollHeight,
      events: {
        registry: window.__eventRegistry,
        registryByType: window.__eventRegistry.reduce((acc, e) => {
          acc[e.type] = (acc[e.type] || 0) + 1;
          return acc;
        }, {})
      },
      scroll: {
        timeline: window.__scrollTimeline,
        maxY: Math.max(...window.__scrollTimeline.map(p => p.y), 0),
        duration: window.__scrollTimeline.length > 0
          ? window.__scrollTimeline[window.__scrollTimeline.length - 1].t - window.__scrollTimeline[0].t
          : 0
      },
      animations: window.__getAnimations(),
      domMutations: window.__domMutations,
      intersections: window.__intersectionEvents
    };
  };

  console.log('[Instrumentation] Loaded successfully v' + window.__instrumentationVersion);
})();
