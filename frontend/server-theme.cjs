module.exports = {
    theme: {
        extend: {
            colors: {
                brand: {
                    purple: '#4B2798',
                    purpleDark: '#351A70',
                    purpleTint: '#F2ECFC',
                    blue: '#4DB8FF',
                    blueDark: '#075B85',
                    blueTint: '#E8F6FF',
                    green: '#66D17E',
                    greenDark: '#17683F',
                    greenTint: '#EAF9EE',
                    ink: '#162235',
                    muted: '#516174',
                    canvas: '#F7F9FC',
                    surface: '#FFFFFF',
                    line: '#DDE4ED',
                }
            },
            fontFamily: {
                sans: ['"Space Grotesk"', 'ui-sans-serif', 'system-ui', 'sans-serif'],
                display: ['"Space Grotesk"', 'ui-sans-serif', 'system-ui', 'sans-serif'],
            },
            // Space Grotesk ships weights 400–700, not 800/900.
            fontWeight: {
                extrabold: '700',
                black: '700',
            },
            fontSize: {
                'display-xl': ['3.5rem', { lineHeight: '1.06', letterSpacing: '-0.045em' }],
                'display-lg': ['3rem', { lineHeight: '1.1', letterSpacing: '-0.04em' }],
                'display-md': ['2.25rem', { lineHeight: '1.15', letterSpacing: '-0.035em' }],
                'heading-1': ['2rem', { lineHeight: '1.15', letterSpacing: '-0.035em' }],
                'heading-2': ['1.5rem', { lineHeight: '1.2', letterSpacing: '-0.025em' }],
                'heading-3': ['1.25rem', { lineHeight: '1.3', letterSpacing: '-0.015em' }],
                'heading-4': ['1.125rem', { lineHeight: '1.3', letterSpacing: '-0.01em' }],
                'body-lg': ['1.125rem', { lineHeight: '1.65' }],
                'body-md': ['1rem', { lineHeight: '1.55' }],
                'body-sm': ['0.875rem', { lineHeight: '1.55' }],
                'body-xs': ['0.75rem', { lineHeight: '1.5' }],
                'price-xl': ['2rem', { lineHeight: '1.1', letterSpacing: '-0.02em' }],
                'price-lg': ['1.5rem', { lineHeight: '1.1', letterSpacing: '-0.02em' }],
                'price-md': ['1.25rem', { lineHeight: '1.2', letterSpacing: '-0.02em' }],
                'price-sm': ['1rem', { lineHeight: '1.2' }],
            }
        }
    }
}
