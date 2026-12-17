/**
 * 轻量 Markdown → HTML 渲染器（微信小程序 rich-text 专用）
 *
 * 设计目标：
 *  - 零依赖，直接放进小程序即可用
 *  - 输出带「内联样式」的 HTML，规避 rich-text 不支持外部 CSS 的限制
 *  - 先转义后解析，避免 XSS
 *
 * 支持：标题、加粗/斜体/删除线、行内代码、代码块、有序/无序列表、
 *       引用、分割线、表格、链接、段落。
 */

// 用私有区字符做行内代码占位符，避免与正文冲突，也避免被加粗/斜体规则改写
var CODE_OPEN = String.fromCharCode(0xE000)
var CODE_CLOSE = String.fromCharCode(0xE001)
var CODE_RESTORE_RE = new RegExp(CODE_OPEN + '(\\d+)' + CODE_CLOSE, 'g')

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
}

// 只放行安全协议，防止 javascript: 之类的链接
function safeUrl(url) {
  var u = String(url || '').trim()
  if (/^(https?:|mailto:|tel:|#|\/)/i.test(u)) return u
  return '#'
}

function renderInline(text) {
  var html = escapeHtml(text)
  var codes = []

  // 行内代码先占位
  html = html.replace(/`([^`]+)`/g, function (m, code) {
    codes.push(code)
    return CODE_OPEN + (codes.length - 1) + CODE_CLOSE
  })

  // 图片降级为链接（rich-text 显示远程图片需配置业务域名）
  html = html.replace(/!\[([^\]]*)\]\(([^)\s]+)\)/g, function (m, alt, url) {
    return '<a href="' + safeUrl(url) + '" style="color:#2f7d32;text-decoration:underline;">'
      + (alt || '图片') + '</a>'
  })

  // 链接
  html = html.replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, function (m, label, url) {
    return '<a href="' + safeUrl(url) + '" style="color:#2f7d32;text-decoration:underline;">'
      + label + '</a>'
  })

  // 删除线
  html = html.replace(/~~([^~]+)~~/g, '<del>$1</del>')

  // 加粗
  html = html.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>')

  // 斜体
  html = html.replace(/\*([^*\n]+)\*/g, '<em>$1</em>')

  // 还原行内代码
  html = html.replace(CODE_RESTORE_RE, function (m, i) {
    return '<code style="background:#efe6cf;color:#a3541f;padding:1px 5px;border-radius:4px;font-size:12px;">'
      + (codes[Number(i)] || '') + '</code>'
  })

  return html
}

function splitRow(line) {
  return line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map(function (c) {
    return c.trim()
  })
}

function buildTable(headerCells, bodyRows) {
  var th = headerCells.map(function (c) {
    return '<th style="background:#efe6cf;padding:6px 10px;text-align:left;font-weight:700;border:1px solid #d9c8a3;">'
      + renderInline(c) + '</th>'
  }).join('')
  var rows = bodyRows.map(function (r) {
    var tds = r.map(function (c) {
      return '<td style="padding:6px 10px;border:1px solid #d9c8a3;">' + renderInline(c) + '</td>'
    }).join('')
    return '<tr>' + tds + '</tr>'
  }).join('')
  return '<table style="border-collapse:collapse;margin:8px 0;width:100%;font-size:13px;">'
    + '<thead><tr>' + th + '</tr></thead>'
    + '<tbody>' + rows + '</tbody></table>'
}

function renderMarkdown(src) {
  if (!src) return ''
  var lines = String(src).replace(/\r\n?/g, '\n').split('\n')
  var html = []
  var paragraph = []
  var i = 0

  function flushParagraph() {
    if (paragraph.length) {
      html.push('<p style="margin:0 0 8px 0;line-height:1.7;">'
        + renderInline(paragraph.join('\n')) + '</p>')
      paragraph = []
    }
  }

  while (i < lines.length) {
    var line = lines[i]

    // 1. 围栏代码块 ```
    if (/^\s*```/.test(line)) {
      flushParagraph()
      var buf = []
      i++
      while (i < lines.length && !/^\s*```\s*$/.test(lines[i])) {
        buf.push(lines[i])
        i++
      }
      i++ // 跳过收尾 ```
      html.push('<pre style="background:#2b2b2b;color:#f0e6c8;padding:10px;border-radius:8px;'
        + 'white-space:pre-wrap;word-break:break-all;font-size:12px;line-height:1.5;margin:0 0 8px 0;">'
        + escapeHtml(buf.join('\n')) + '</pre>')
      continue
    }

    // 2. 表格
    if (/^\s*\|.*\|\s*$/.test(line)
      && i + 1 < lines.length
      && /^\s*\|[\s:|-]+\|\s*$/.test(lines[i + 1])) {
      flushParagraph()
      var headerCells = splitRow(line)
      i += 2 // 跳过表头与分隔行
      var bodyRows = []
      while (i < lines.length && /^\s*\|.*\|\s*$/.test(lines[i])) {
        bodyRows.push(splitRow(lines[i]))
        i++
      }
      html.push(buildTable(headerCells, bodyRows))
      continue
    }

    // 3. 标题
    var heading = line.match(/^(#{1,6})\s+(.*)$/)
    if (heading) {
      flushParagraph()
      var level = heading[1].length
      var size = [22, 19, 17, 15, 14, 13][level - 1] || 14
      html.push('<h' + level + ' style="font-size:' + size + 'px;font-weight:700;'
        + 'margin:12px 0 6px 0;line-height:1.4;">'
        + renderInline(heading[2].trim()) + '</h' + level + '>')
      i++
      continue
    }

    // 4. 分割线
    if (/^\s*([-*_])\s*(\1\s*){2,}$/.test(line)) {
      flushParagraph()
      html.push('<hr style="border:none;border-top:2px solid #e2d5b8;margin:12px 0;" />')
      i++
      continue
    }

    // 5. 引用
    if (/^\s*>\s?/.test(line)) {
      flushParagraph()
      var quote = []
      while (i < lines.length && /^\s*>\s?/.test(lines[i])) {
        quote.push(lines[i].replace(/^\s*>\s?/, ''))
        i++
      }
      html.push('<blockquote style="border-left:3px solid #d98e2b;background:#f3e8cd;'
        + 'padding:6px 10px;margin:0 0 8px 0;color:#6b5a41;">'
        + renderInline(quote.join('\n')) + '</blockquote>')
      continue
    }

    // 6. 列表（无序 / 有序）
    var ulItem = line.match(/^\s*[-*+]\s+(.*)$/)
    var olItem = line.match(/^\s*\d+[.)]\s+(.*)$/)
    if (ulItem || olItem) {
      flushParagraph()
      var ordered = !!olItem
      var items = []
      while (i < lines.length) {
        var li = ordered
          ? lines[i].match(/^\s*\d+[.)]\s+(.*)$/)
          : lines[i].match(/^\s*[-*+]\s+(.*)$/)
        if (!li) break
        items.push('<li style="margin:2px 0;">' + renderInline(li[1]) + '</li>')
        i++
      }
      var tag = ordered ? 'ol' : 'ul'
      html.push('<' + tag + ' style="margin:0 0 8px 0;padding-left:20px;line-height:1.7;">'
        + items.join('') + '</' + tag + '>')
      continue
    }

    // 7. 空行
    if (/^\s*$/.test(line)) {
      flushParagraph()
      i++
      continue
    }

    // 8. 普通段落
    paragraph.push(line)
    i++
  }

  flushParagraph()
  return html.join('')
}

module.exports = {
  toHtml: renderMarkdown,
  escapeHtml: escapeHtml,
}
