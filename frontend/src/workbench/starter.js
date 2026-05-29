export function createBlankDraft() {
  return {
    templateId: null,
    name: 'Untitled',
    note: '',
    markdownSource: [
      '# Report',
      '',
      '{% summary %}',
      '',
      '{% data_table %}',
      '',
      '{% conclusion %}',
    ].join('\n'),
    fillings: {
      summary: {
        type: 'llm',
        prompt: 'Write a concise summary for the report.',
      },
      data_table: {
        type: 'llm',
        prompt: 'Describe the table data in a factual tone.',
      },
      conclusion: {
        type: 'llm',
        prompt: 'Write a short conclusion for the report.',
      },
    },
    exampleParams: {},
  };
}
