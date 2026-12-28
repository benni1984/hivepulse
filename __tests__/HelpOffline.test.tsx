import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import React from 'react';
import en from '@/app/[locale]/help/[slug]/content/inspections';
import de from '@/app/[locale]/help/[slug]/content/inspections.de';
import fr from '@/app/[locale]/help/[slug]/content/inspections.fr';
import es from '@/app/[locale]/help/[slug]/content/inspections.es';
import pl from '@/app/[locale]/help/[slug]/content/inspections.pl';

const Screenshot = (() => null) as never;

// Recording without a signal cannot be found by looking, so the page about recording says it,
// with the label the apps show on a waiting inspection (#447).
describe('the inspections help page explains recording without a connection', () => {
  it.each([
    ['en', en, 'Waiting to upload'],
    ['de', de, 'Wartet auf Upload'],
    ['fr', fr, 'En attente d’envoi'],
    ['es', es, 'Pendiente de subir'],
    ['pl', pl, 'Czeka na przesłanie'],
  ])('%s', (_locale, Content, label) => {
    render(<Content Screenshot={Screenshot} />);
    expect(screen.getByText(label)).toBeInTheDocument();
  });
});
