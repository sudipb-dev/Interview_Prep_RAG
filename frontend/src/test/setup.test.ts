import { describe, it, expect } from 'vitest';

describe('Frontend Setup', () => {
  it('should have test infrastructure working', () => {
    expect(1 + 1).toBe(2);
  });

  it('should have TypeScript working', () => {
    const greeting: string = 'AI Interview Assistant';
    expect(greeting).toContain('AI');
  });
});
