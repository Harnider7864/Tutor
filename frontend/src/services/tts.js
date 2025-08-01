// Text-to-Speech Service for Multilingual Support
class TTSService {
  constructor() {
    this.isPlaying = false;
    this.currentLanguage = 'en';
    this.voiceMap = {
      en: 'US English Female',
      hi: 'Hindi Female',
    };
  }

  // Check if ResponsiveVoice is available
  isAvailable() {
    return typeof window !== 'undefined' && window.responsiveVoice;
  }

  // Speak text in specified language
  speak(text, language = 'en', options = {}) {
    if (!this.isAvailable()) {
      console.warn('ResponsiveVoice is not available');
      return Promise.resolve();
    }

    return new Promise((resolve, reject) => {
      if (this.isPlaying) {
        this.stop();
      }

      const voice = this.voiceMap[language] || this.voiceMap['en'];
      const params = {
        rate: options.rate || 0.8,
        pitch: options.pitch || 1,
        volume: options.volume || 1,
        onend: () => {
          this.isPlaying = false;
          resolve();
        },
        onerror: (error) => {
          this.isPlaying = false;
          reject(error);
        },
      };

      this.isPlaying = true;
      window.responsiveVoice.speak(text, voice, params);
    });
  }

  // Stop current speech
  stop() {
    if (this.isAvailable() && this.isPlaying) {
      window.responsiveVoice.cancel();
      this.isPlaying = false;
    }
  }

  // Pause current speech
  pause() {
    if (this.isAvailable() && this.isPlaying) {
      window.responsiveVoice.pause();
    }
  }

  // Resume paused speech
  resume() {
    if (this.isAvailable()) {
      window.responsiveVoice.resume();
    }
  }

  // Get available voices for a language
  getVoices(language = 'en') {
    if (!this.isAvailable()) {
      return [];
    }

    const voices = window.responsiveVoice.getVoices();
    return voices.filter(voice => voice.lang.startsWith(language));
  }

  // Set default language
  setLanguage(language) {
    this.currentLanguage = language;
  }

  // Get current playing status
  getStatus() {
    return {
      isPlaying: this.isPlaying,
      isAvailable: this.isAvailable(),
      currentLanguage: this.currentLanguage,
    };
  }
}

// Create and export singleton instance
const ttsService = new TTSService();
export default ttsService;

// React hook for using TTS service
export function useTTS() {
  const [isPlaying, setIsPlaying] = React.useState(false);
  const [isAvailable, setIsAvailable] = React.useState(false);

  React.useEffect(() => {
    // Check if ResponsiveVoice is loaded
    const checkAvailability = () => {
      setIsAvailable(ttsService.isAvailable());
    };

    // Initial check
    checkAvailability();

    // Check periodically in case script loads late
    const interval = setInterval(() => {
      if (!isAvailable) {
        checkAvailability();
      }
    }, 1000);

    return () => clearInterval(interval);
  }, [isAvailable]);

  const speak = async (text, language, options) => {
    try {
      setIsPlaying(true);
      await ttsService.speak(text, language, options);
      setIsPlaying(false);
    } catch (error) {
      setIsPlaying(false);
      console.error('TTS Error:', error);
    }
  };

  const stop = () => {
    ttsService.stop();
    setIsPlaying(false);
  };

  const pause = () => {
    ttsService.pause();
  };

  const resume = () => {
    ttsService.resume();
  };

  return {
    speak,
    stop,
    pause,
    resume,
    isPlaying,
    isAvailable,
  };
}