"""Cómo se escriben los números, los importes, las fechas y las listas: igual en todas las pantallas."""


def miles(n):
    """1234 → '1.234'."""
    return f'{int(n):,}'.replace(',', '.')


def plural(n, uno, varios):
    """'1 factura', '1.234 facturas'."""
    return '%s %s' % (miles(n), uno if n == 1 else varios)


def cifra(x):
    """1294.5 → '1.294,50'."""
    return f'{x:,.2f}'.translate(str.maketrans(',.', '.,'))


def euros(x):
    return cifra(x) + ' €'


def dia(fecha):
    """'dd/mm/aaaa' de una fecha, sea un date o un texto (aaaa-mm-dd, con hora o sin ella); '' si no la hay."""
    t = str(fecha or '')
    return '%s/%s/%s' % (t[8:10], t[5:7], t[:4]) if len(t) >= 10 else ''


def dia_y_hora(fecha):
    """'dd/mm/aaaa hh:mm' de un texto (aaaa-mm-dd hh:mm…); '' si no la hay."""
    t = str(fecha or '')
    return '%s %s' % (dia(t), t[11:16]) if len(t) >= 16 else ''


def mayuscula(texto):
    return texto[:1].upper() + texto[1:]


def minuscula(texto):
    return texto[:1].lower() + texto[1:]


def lista(cosas, maximo=6):
    """'a', 'a y b', 'a, b y c'; con más de «maximo» (None: todas), las primeras y 'y N más'."""
    cosas = list(cosas)
    if maximo and len(cosas) > maximo:
        cosas = cosas[:maximo - 1] + ['%d más' % (len(cosas) - maximo + 1)]
    return ''.join(cosas) if len(cosas) < 2 else ', '.join(cosas[:-1]) + ' y ' + cosas[-1]
