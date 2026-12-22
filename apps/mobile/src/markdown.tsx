import { openBrowserAsync } from 'expo-web-browser';
import { lexer, type Token, type Tokens } from 'marked';
import { Fragment, type ReactNode } from 'react';
import { Platform, StyleSheet, Text, View } from 'react-native';

import { color, s } from './ui';

const mono = Platform.select({ ios: 'Menlo', default: 'monospace' });

/** http(s)만 연다. javascript: 같은 주소는 글자로만 보인다. */
export const openLink = (url: string) => {
  if (/^https?:\/\//i.test(url)) openBrowserAsync(url).catch(() => {});
};

const unescape = (t: string) =>
  t.replace(/&(lt|gt|quot|#39|amp);/g, (_, e: string) => ({ lt: '<', gt: '>', quot: '"', '#39': "'", amp: '&' })[e]!);

function inline(tokens: Token[] = []): ReactNode {
  return tokens.map((t, i) => {
    const kids = 'tokens' in t && t.tokens?.length ? inline(t.tokens) : unescape('text' in t ? String(t.text) : t.raw);
    switch (t.type) {
      case 'strong': return <Text key={i} style={{ fontWeight: '700' }}>{kids}</Text>;
      case 'em': return <Text key={i} style={{ fontStyle: 'italic' }}>{kids}</Text>;
      case 'del': return <Text key={i} style={{ textDecorationLine: 'line-through' }}>{kids}</Text>;
      case 'codespan': return <Text key={i} style={m.code}>{kids}</Text>;
      case 'link': return <Text key={i} accessibilityRole="link" style={m.link} onPress={() => openLink((t as Tokens.Link).href)}>{kids}</Text>;
      case 'br': return '\n';
      default: return <Fragment key={i}>{kids}</Fragment>;
    }
  });
}

function block(t: Token, key: number): ReactNode {
  switch (t.type) {
    case 'space': return null;
    case 'heading': return <Text key={key} accessibilityRole="header" style={[s.h2, { marginTop: 8 }]}>{inline(t.tokens)}</Text>;
    case 'code': return <Text key={key} style={m.pre}>{t.text}</Text>;
    case 'blockquote': return <View key={key} style={m.quote}>{(t.tokens ?? []).map(block)}</View>;
    case 'hr': return <View key={key} style={{ height: 1, backgroundColor: color.line }} />;
    case 'list': {
      const l = t as Tokens.List;
      return (
        <View key={key} style={{ gap: 4 }}>
          {l.items.map((item, i) => (
            <View key={i} style={{ flexDirection: 'row', gap: 8 }}>
              <Text style={s.body}>{l.ordered ? `${Number(l.start || 1) + i}.` : '•'}</Text>
              <View style={{ flex: 1, gap: 4 }}>{item.tokens.map(block)}</View>
            </View>
          ))}
        </View>
      );
    }
    case 'table': {
      const tb = t as Tokens.Table;
      return (
        <View key={key} style={m.table}>
          {[tb.header, ...tb.rows].map((row, r) => (
            <View key={r} style={{ flexDirection: 'row' }}>
              {row.map((c, i) => <Text key={i} style={[s.body, m.cell, r === 0 && { fontWeight: '700' }]}>{inline(c.tokens)}</Text>)}
            </View>
          ))}
        </View>
      );
    }
    default: return <Text key={key} style={s.body}>{'tokens' in t && t.tokens ? inline(t.tokens) : unescape(t.raw)}</Text>;
  }
}

export function Markdown({ children }: { children: string }) {
  return <View style={{ gap: 10 }}>{lexer(children, { gfm: true, breaks: true }).map(block)}</View>;
}

const m = StyleSheet.create({
  code: { fontFamily: mono, fontSize: 13, backgroundColor: '#f1f3f5' },
  pre: { fontFamily: mono, fontSize: 13, backgroundColor: '#f6f8fa', padding: 12, borderRadius: 8, color: color.fg },
  link: { color: color.accent, textDecorationLine: 'underline' },
  quote: { borderLeftWidth: 3, borderLeftColor: color.line, paddingLeft: 12, gap: 8 },
  table: { borderWidth: 1, borderColor: color.line },
  cell: { flex: 1, borderWidth: 0.5, borderColor: color.line, padding: 6 },
});
