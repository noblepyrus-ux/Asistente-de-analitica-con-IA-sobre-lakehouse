def formato_unidades(valor):
    return format(valor, ",.0f").replace(",", ".")


def analizar_productos(grafica):
    """Compara las cantidades de los productos incluidos en la respuesta."""
    serie = grafica["data"][0]
    orden = sorted(zip(serie["x"], serie["y"]), key=lambda par: par[0], reverse=True)
    mayor, primero = orden[0]
    segundo_valor, segundo = orden[1]
    inicio = f"Entre los {len(orden)} productos mostrados, "
    if mayor == segundo_valor:
        lideres = ", ".join(nombre for valor, nombre in orden if valor == mayor)
        return inicio + f"{lideres} comparten el primer lugar con {formato_unidades(mayor)} unidades cada uno."
    return (inicio + f"{primero} encabeza la lista con {formato_unidades(mayor)} unidades. "
            f"Supera a {segundo} por {formato_unidades(mayor - segundo_valor)} unidades.")
