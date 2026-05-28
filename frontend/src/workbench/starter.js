export function createBlankDraft() {
  return {
    templateId: null,
    name: 'Untitled Report',
    note: '',
    markdownSource: [
      '# Executive Summary',
      '',
      '{% summary %}',
      '',
      '# Key Data',
      '',
      '{% data_table %}',
      '',
      '# Conclusion',
      '',
      '{% conclusion %}',
    ].join('\n'),
    fillings: {
      summary: {
        type: 'llm',
        prompt: 'Summarize the main findings for {{company}}.',
      },
      data_table: {
        type: 'llm',
        prompt: 'Produce a compact markdown table for the latest business metrics of {{company}}.',
      },
      conclusion: {
        type: 'llm',
        prompt: 'Write a concise conclusion and next steps for {{company}}.',
      },
    },
    exampleParams: {
      company: 'Acme Corp',
    },
  };
}
