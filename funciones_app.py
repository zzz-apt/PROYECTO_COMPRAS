import asyncio
import time
import random
import selenium.webdriver.common.by 
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
import FUNCIONES
from cuentas import CUENTAS

montoIngresado = False

def log_consola(etiqueta, mensaje, color=None):
    hora = FUNCIONES.datetime.now().strftime('%H:%M:%S')
    c = color or FUNCIONES.Fore.WHITE
    print(f"{FUNCIONES.Style.DIM}[{hora}]{FUNCIONES.Style.RESET_ALL} {c}[{etiqueta}]{FUNCIONES.Style.RESET_ALL} {mensaje}")

def seleccionarElemento(selector, time_wait=3):
    by = selenium.webdriver.common.by.By.XPATH if (selector.startswith('/') or selector.startswith('(')) else selenium.webdriver.common.by.By.CSS_SELECTOR
    
    try:
        selenium.webdriver.support.ui.WebDriverWait(FUNCIONES.driver, time_wait).until(
            EC.invisibility_of_element_located((selenium.webdriver.common.by.By.CLASS_NAME, "overlay"))
        )
    except Exception:
        pass

    elemento = FUNCIONES.wait.until(EC.visibility_of_element_located((by, selector)))
    elemento = FUNCIONES.wait.until(EC.element_to_be_clickable((by, selector)))
    return elemento

def hacerClick(selector, show=True):
    try:
        elemento = seleccionarElemento(selector)
        # time.sleep(random.uniform(0.1, 0.3))
        elemento.click()
        return True
    except Exception as e:
        if show:
            log_consola("ERROR", f"No se pudo hacer click en {selector}: {str(e).splitlines()[0]}", FUNCIONES.Fore.RED)
        return False

def escribir(selector, texto):
    try:
        elemento = seleccionarElemento(selector)
        elemento.clear()
        elemento.send_keys(texto)
        return True
    except Exception as e:
        log_consola("ERROR", f"No se pudo escribir en {selector}: {str(e).splitlines()[0]}", FUNCIONES.Fore.RED)
        return False

def cerrarSesion():
    try:
        hacerClick("/html/body/app/melp-standard-layout/melp-header/div/div[3]/div/div/span")
        hacerClick("//span[text()='Cerrar sesión']")
        log_consola("SESIÓN", "Sesión cerrada correctamente.", FUNCIONES.Fore.MAGENTA)
    except Exception as e:
        print(f"No se pudo cerrar sesión: {e}")

def llenarFormularioCompra(Datos):
    fecha_inicio = FUNCIONES.datetime.now()
    segundos = fecha_inicio.second
    milesimas = fecha_inicio.microsecond // 1000

    try:
        mecanismo = seleccionarElemento('//*[contains(text(), "Comisión (0,50%) (Bs.)")] | //*[contains(text(), "Comisión (0,20%) (Bs.)")] | //*[contains(text(), "En estos momentos no hay disponibilidad de divisas para realizar la operación.")] | //*[contains(text(), "Algo ha salido mal...")] | //*[contains(text(), "En este momento el Mercado de divisas se encuentra cerrado")] | //*[contains(text(), "El tiempo de tu sesión ha finalizado.")] | //*[contains(text(), "¡Lamentamos las molestias ocasionadas!")]').text

        if "Comisión" not in mecanismo:
            if "Algo ha salido mal" in mecanismo:
                log_consola("AVISO", f"{mecanismo} -> Presionando Regresar...", FUNCIONES.Fore.YELLOW)
                hacerClick("//button[contains(., 'Regresar')]")
                time.sleep(0.5)
            else:
                log_consola("ERROR", mecanismo, FUNCIONES.Fore.RED)
                cerrarSesion()
            return False

        if mecanismo == "Comisión (0,20%) (Bs.)" and Datos['mecanismo']['menudeo'][0] is None and Datos['mecanismo']['intervencion'] is not None:
            log_consola("AVISO", "Comisión (0,20%) (Menudeo) detectada en lugar de Intervención. Volviendo atrás...", FUNCIONES.Fore.YELLOW)
            FUNCIONES.driver.back()
            time.sleep(0.5)
            return False
    except Exception as e:
        print(f'error al detectar mecanismo o mensaje: {e}')
        mecanismo = ""

    try:
        hacerClick('//*[@id="mat-select-value-0"]/span | (//mat-select)[1]')
    except Exception:
        log_consola("AVISO", "No se pudo hacer click en el select DESDE MI CUENTA", FUNCIONES.Fore.YELLOW)

    if Datos['cuenta'] == 'corriente':
        try:
            hacerClick("//mat-option//*[contains(text(), 'Cuenta Corriente')]")
        except Exception:
            print('no se selecciono cuenta corriente')

    if Datos['cuenta'] == 'ahorro':
        try:
            hacerClick("//mat-option//*[contains(text(), 'Cuenta de Ahorro')]")
        except Exception:
            print('no se selecciono cuenta ahorro')

    try:

        if mecanismo == "Comisión (0,50%) (Bs.)":
            log_consola("FORMULARIO", "Intervención Electrónica (0,50%)", FUNCIONES.Fore.GREEN)
            try:
                FUNCIONES.driver.execute_script(f"""            
            (document.querySelector('#mat-select-1') || document.querySelectorAll('mat-select')[1]).click();
            document.querySelector('#mat-option-3').click();
            
            (document.querySelector('#mat-select-2') || document.querySelectorAll('mat-select')[2]).click();
            document.querySelector('#mat-option-14').click();
            """)
            except Exception as e:
                log_consola("ERROR", f"Script ORIGEN DE LOS FONDOS: {str(e).splitlines()[0]}", FUNCIONES.Fore.RED)
        elif mecanismo == "Comisión (0,20%) (Bs.)":
            if Datos['mecanismo']['menudeo'][0] is None and Datos['mecanismo']['intervencion'] is not None:
                print(f"{FUNCIONES.Fore.YELLOW}Detectada Comisión (0,20%) (Menudeo) cuando se buscaba Intervención. Volviendo a la página anterior...{FUNCIONES.Style.RESET_ALL}")
                FUNCIONES.driver.back()
                time.sleep(0.5)
                return False

            log_consola("FORMULARIO", "Menudeo (0,20%)", FUNCIONES.Fore.CYAN)    
            CtaUsd = 'Cuenta Moneda Extranjera USD - ••••'
            if Datos['mecanismo']['menudeo'][1] == 'C':
                CtaUsd += str(Datos['cuentaCash'])
            elif Datos['usarCuenta'] == 'E':
                CtaUsd += str(Datos['cuentaElectronica'])
            try:
                FUNCIONES.driver.execute_script(f"""
        (document.querySelector('#mat-select-value-3') || document.querySelectorAll('mat-select')[3]).click();  
        document.evaluate('//mat-option//*[contains(text(), "{CtaUsd}")]', document, null, XPathResult.FIRST_ORDERED_NODE_TYPE, null).singleNodeValue.click();
        
        (document.querySelector('#mat-select-1') || document.querySelectorAll('mat-select')[1]).click();
        document.querySelector('#mat-option-3').click();
        
        (document.querySelector('#mat-select-2') || document.querySelectorAll('mat-select')[2]).click();
        document.querySelector('#mat-option-14').click();
        """)
            except Exception as e:
                log_consola("ERROR", f"Script ORIGEN DE LOS FONDOS: {str(e).splitlines()[0]}", FUNCIONES.Fore.RED)
    except Exception as e:
        print(f'error except: {e}')

    try:
        if not hacerClick('/html/body/app/melp-standard-layout/div/div/melp-buy-foreign-currency/melp-standard-card-layout/div/div/div[1]/div[2]/melp-button-wrapper/div/div[2]/button[2]'):
            log_consola("AVISO", "No se pudo presionar el botón Continuar", FUNCIONES.Fore.YELLOW)
            try:  
                seleccionarElemento("//*[contains(text(), 'El monto a comprar es mayor al saldo disponible de tu cuenta.')]")
                print(f"{FUNCIONES.Fore.RED} ------ El monto a comprar es mayor al saldo en la cuenta de {Datos['cuenta']} ------ {FUNCIONES.Style.RESET_ALL}")
                if Datos.get('2_Cuentas'):
                    print(FUNCIONES.Fore.YELLOW + '------ Cambiando Cuenta ------' + FUNCIONES.Style.RESET_ALL)
                    try:
                        seleccionarElemento('(//mat-select)[1]').click()
                    except Exception:
                        pass
                    
                    if Datos['cuenta'] == 'corriente':
                        try:
                            hacerClick("//mat-option//*[contains(text(), 'Cuenta de Ahorro')]")
                            if not hacerClick('/html/body/app/melp-standard-layout/div/div/melp-buy-foreign-currency/melp-standard-card-layout/div/div/div[1]/div[2]/melp-button-wrapper/div/div[2]/button[2]'):
                                verificacionBalance(Datos)
                                cerrarSesion()
                                return False
                        except Exception:
                            pass

                    if Datos['cuenta'] == 'ahorro':
                        try:
                            hacerClick("//mat-option//*[contains(text(), 'Cuenta Corriente')]")
                            if not hacerClick('/html/body/app/melp-standard-layout/div/div/melp-buy-foreign-currency/melp-standard-card-layout/div/div/div[1]/div[2]/melp-button-wrapper/div/div[2]/button[2]'):
                                FUNCIONES.Telegram("------ No se pudo continuar por fondo insuficiente ------")
                                verificacionBalance(Datos)
                                cerrarSesion()
                                return False
                        except Exception:
                            pass
                else:
                    verificacionBalance(Datos)
                    cerrarSesion()
                    return False
            except Exception:      
                log_consola("ERROR", "Hay saldo, pero ocurrió un error en el formulario", FUNCIONES.Fore.RED)
    except Exception:
        print('no se presionó el boton')

    try:
        hacerClick('/html/body/app/melp-standard-layout/div/div/melp-buy-foreign-currency/melp-standard-card-layout/div/div/div[1]/div[2]/melp-button-wrapper/div/div[2]/button[2]')
    except Exception:
        pass

    try:
        FUNCIONES.driver.execute_script("""const click = path => new Promise(res => {
  const i = setInterval(() => {
    const el = document.evaluate(path, document, null, 9, null).singleNodeValue;
    if (el) { clearInterval(i); el.click(); res(); }
  }, 100);
});

(async () => {
  await click('//*[@id="mat-mdc-checkbox-0-input"]');
  await click('/html/body/app/melp-standard-layout/div/div/melp-buy-foreign-currency/melp-standard-card-layout/div/div/div[1]/div[2]/melp-button-wrapper/div/div[2]/button[2]');
})();""")
    except Exception:
        pass

    duracion_form = (FUNCIONES.datetime.now() - fecha_inicio).total_seconds()
    log_consola("FORMULARIO", f"Formulario rellenado y confirmado en {duracion_form:.2f}s.", FUNCIONES.Fore.GREEN)
    return True

def verificacionBalance(Datos):
    try:
        seleccionarElemento("//*[contains(text(), 'Resumen financiero')]")
    except Exception:
        FUNCIONES.driver.get("https://www30.mercantilbanco.com/summary")

    listaBalancesSucios = []
    Balances = []
    for idx in range(2, 5):
        try:
            bal = seleccionarElemento(f"//*[@id='summary']/div/div[1]/melp-summary-all-products/melp-product-list-detail[1]/div/div[{idx}]").text 
            listaBalancesSucios.append(bal)
        except Exception:
            pass

    USD = ""
    try:
        balanceUSD = (((seleccionarElemento("//*[@id='summary']/div/div[1]/melp-summary-all-products/melp-product-list-detail[2]/div/div[3]").text).strip())).split('\n')
        USD = f"{balanceUSD[0]} -> Saldo: {balanceUSD[3]} $."
    except Exception:
        pass

    try:
        for balance_individual in listaBalancesSucios:
            lineas = [linea.strip() for linea in balance_individual.strip().split('\n') if linea.strip()]
            nombre_cuenta = lineas[0]
            monto_cuenta = lineas[3] 
            Balances.append(f"{nombre_cuenta} -> Saldo: {monto_cuenta} Bs.")

        balancesTotales = "\n".join(Balances)
        MSJ = f"--- BALANCE DE LA CUENTA {Datos['nombre']}--- \n{balancesTotales}\n{USD}"
        print(MSJ)
        FUNCIONES.Telegram(MSJ)
    except Exception as e:
        print(f"No se pudo verificar el balance: {e}")

def seleccionarTipoDivisas():
    xpath_dolares = "//*[contains(text(), 'Dólares')]"
    try:
        Intentos = 0
        while not hacerClick(xpath_dolares, show=False) and Intentos < 3:
            if FUNCIONES.VerMensaje():
                return False
            time.sleep(1)
            Intentos += 1
        return True
    except Exception:
        return False

def ingresarMonto(Datos):
    global montoIngresado
    if not montoIngresado:
        if not seleccionarTipoDivisas():
            return False
        try:
            escribir("#buy-foreign-currency-form-first input", str(Datos))
            return True
        except Exception:
            return False
    return True

def clickComprar():
    try:
        hacerClick('/html/body/app/melp-standard-layout/div/div/melp-buy-foreign-currency/melp-standard-card-layout/div/div/div[1]/div[2]/melp-button-wrapper/div/div[2]/button')
        return True
    except Exception:
        return False


# FUNCIONES ASYNCRONAS

async def ingresoPuntualAsync(hora, minuto=0, nombre='alguien', cuenta=None):
    if cuenta is None:
        return

    mecanismo = cuenta['datos']['mecanismo']
    tiene_intervencion = mecanismo['intervencion'] is not None
    tiene_menudeo = mecanismo['menudeo'][0] is not None

    # Si no tiene ningún mecanismo activo, no hace falta esperar
    if not (tiene_intervencion or tiene_menudeo):
        return

    ahora = FUNCIONES.datetime.now()
    objetivo = ahora.replace(hour=hora, minute=minuto, second=0, microsecond=0)

    # Si la hora actual es menor a la hora objetivo, espera hasta alcanzarla
    if ahora < objetivo:
        segundos_espera = (objetivo - ahora).total_seconds()
        log_consola("ESPERA", f"Iniciando sesión a las {FUNCIONES.Style.BRIGHT}{hora:02d}:{minuto:02d}{FUNCIONES.Style.RESET_ALL} ({segundos_espera:.0f}s) para {FUNCIONES.Fore.CYAN}{nombre}{FUNCIONES.Style.RESET_ALL}...", FUNCIONES.Fore.YELLOW)
        while FUNCIONES.datetime.now() < objetivo:
            await asyncio.sleep(0.5)
        log_consola("OK", f"Hora alcanzada ({hora:02d}:{minuto:02d}), continuando con {nombre}...", FUNCIONES.Fore.GREEN)

async def compraPuntualAsync(hora, minuto, nombre, monto):
    global montoIngresado
    if not await asyncio.to_thread(ingresarMonto, monto):
        return False

    montoIngresado = True

    ahora = FUNCIONES.datetime.now()
    objetivo = ahora.replace(hour=hora, minute=minuto, second=0, microsecond=0)

    # Si aún no hemos llegado a la hora:minuto de apertura (ej. son las 8:50 y abre a las 9:00)
    if ahora < objetivo:
        segundos_espera = (objetivo - ahora).total_seconds()
        log_consola("ESPERA", f"Apertura a las {FUNCIONES.Style.BRIGHT}{hora:02d}:{minuto:02d}{FUNCIONES.Style.RESET_ALL} ({segundos_espera:.0f}s) para {FUNCIONES.Fore.CYAN}{nombre}{FUNCIONES.Style.RESET_ALL}...", FUNCIONES.Fore.YELLOW)
        while FUNCIONES.datetime.now() < objetivo:
            await asyncio.sleep(0.5)

    log_consola("COMPRA", "Procediendo con la compra...", FUNCIONES.Fore.GREEN + FUNCIONES.Style.BRIGHT)
    return True

async def intentar_compra(cuenta, nombre, hora_ing, min_ing, hora_compra, min_compra, monto, session_bot, es_menudeo=False):
    global montoIngresado

    await ingresoPuntualAsync(hora_ing, min_ing, nombre, cuenta)
    print(f"\n{FUNCIONES.Fore.CYAN}{FUNCIONES.Style.BRIGHT}================ {nombre} | {hora_compra:02d}:{min_compra:02d} ================{FUNCIONES.Style.RESET_ALL}")

    try:
        # Inicio de sesión
        login_exito = await asyncio.to_thread(FUNCIONES.inicio_sesion, cuenta['inicio'], es_menudeo)
        if not login_exito:
            print(f"{FUNCIONES.Fore.RED}Falló el inicio de sesión para {nombre}.{FUNCIONES.Style.RESET_ALL}")
            return False

        # Preguntas de seguridad
        preguntas_exito = await asyncio.to_thread(FUNCIONES.ResolverPreguntasSeguridad, cuenta['preguntas'])
        if not preguntas_exito:
            print(f"{FUNCIONES.Fore.RED}Falló la resolución de preguntas de seguridad para {nombre}.{FUNCIONES.Style.RESET_ALL}")
            return False

        # Monitor
        session_bot.iniciar_monitor()

        # 1 intento inicial + 2 reintentos (3 intentos en total sin cerrar sesión entre ellos)
        max_intentos = 3
        for intento in range(1, max_intentos + 1):
            if not await asyncio.to_thread(FUNCIONES.MercadoDivisas):
                print(f"{FUNCIONES.Fore.RED}Error al entrar a Mercado Divisas para {nombre}{FUNCIONES.Style.RESET_ALL}")
                await asyncio.to_thread(cerrarSesion)
                return False

            montoIngresado = False

            # Espera hasta la hora exacta de compra (en reintentos ya habrá pasado y entra directo)
            if not await compraPuntualAsync(hora_compra, min_compra, nombre, monto):
                await asyncio.to_thread(cerrarSesion)
                return False

            log_consola("COMPRA", f"Ejecutando formulario (intento {intento}/{max_intentos})...", FUNCIONES.Fore.CYAN)
            exito = await asyncio.to_thread(FUNCIONES.compra, cuenta['datos'])

            if exito:
                log_consola("ÉXITO", f"¡Compra completada para {nombre}!", FUNCIONES.Fore.GREEN + FUNCIONES.Style.BRIGHT)
                return True

            # Si el flujo ya cerró la sesión (ej. "La compra no fue exitosa", sin saldo, etc.), no reintentar sin sesión
            if "/login" in FUNCIONES.driver.current_url:
                log_consola("AVISO", "La sesión fue cerrada durante el intento. Pasando al siguiente ciclo.", FUNCIONES.Fore.YELLOW)
                return False

            if intento < max_intentos:
                log_consola("REINTENTO", f"Reintentando compra para {nombre} ({intento}/{max_intentos - 1})...", FUNCIONES.Fore.YELLOW)
                await asyncio.sleep(0.5)

        log_consola("FIN", f"Agotados los {max_intentos} intentos para {nombre}. Esperando próximo horario.", FUNCIONES.Fore.RED)
        if "/login" not in FUNCIONES.driver.current_url:
            await asyncio.to_thread(cerrarSesion)
        return False

    except Exception as e:
        print(f"{FUNCIONES.Fore.RED}Error crítico en el ciclo de {nombre}: {e}{FUNCIONES.Style.RESET_ALL}")
        try:
            await asyncio.to_thread(cerrarSesion)
        except Exception:
            pass
        return False

async def ejecutarCicloCuentas(mostrar_config=True):
    """La misma funcion para procesar las cuentas pero asyncrona para que no afecte al monitor"""
    cuentasActivas = [
        c for c in CUENTAS 
        if c.get('activo', False) and not FUNCIONES.check(c.get('nombre_id'))
    ]

    if not cuentasActivas:
        print('No hay cuentas activas, finalizando el programa...')
        return

    session_bot = await FUNCIONES.MercantilSeleniumSession.get_instance()

    # Mostrar configuración real solo una vez al iniciar
    if mostrar_config:
        FUNCIONES.aplicar_user_agent()
        ua_actual = FUNCIONES.obtener_user_agent_actual()
        ip_actual = FUNCIONES.ipProxys()
        proxy_nombre = FUNCIONES.PROXY_ACTIVO
        proxy_detalle = FUNCIONES.PROXYS.get(proxy_nombre) or "Directo (sin proxy)"
        modo_ua = "Teléfono" if FUNCIONES.USAR_USER_AGENT_TELEFONO else "Navegador normal"

        print(f"\n{FUNCIONES.Fore.CYAN}{FUNCIONES.Style.BRIGHT}================ CONFIGURACIÓN INICIAL ================{FUNCIONES.Style.RESET_ALL}")
        print(f"{FUNCIONES.Fore.YELLOW}IP:         {FUNCIONES.Fore.WHITE}{ip_actual}{FUNCIONES.Style.RESET_ALL}")
        print(f"{FUNCIONES.Fore.YELLOW}Proxy:      {FUNCIONES.Fore.WHITE}{proxy_nombre} ({proxy_detalle}){FUNCIONES.Style.RESET_ALL}")
        print(f"{FUNCIONES.Fore.YELLOW}User-Agent: {FUNCIONES.Fore.CYAN}[{modo_ua}] {FUNCIONES.Fore.WHITE}{ua_actual}{FUNCIONES.Style.RESET_ALL}")
        for c in cuentasActivas:
            nom_c = c['datos']['nombre']
            m_int = c['datos']['mecanismo']['intervencion']
            m_men = c['datos']['mecanismo']['menudeo'][0]
            partes_monto = []
            if m_int is not None:
                partes_monto.append(f"Intervención: {m_int}")
            if m_men is not None:
                partes_monto.append(f"Menudeo: {m_men}")
            resumen_monto = " | ".join(partes_monto) if partes_monto else "Sin monto"
            print(f"{FUNCIONES.Fore.YELLOW}Cuenta:     {FUNCIONES.Fore.GREEN}{nom_c}{FUNCIONES.Fore.WHITE} -> {resumen_monto}{FUNCIONES.Style.RESET_ALL}")
        print(f"{FUNCIONES.Fore.CYAN}{FUNCIONES.Style.BRIGHT}======================================================={FUNCIONES.Style.RESET_ALL}\n")

    for cuenta in cuentasActivas[:]:
        nombre = cuenta['datos']['nombre']

        if FUNCIONES.check(nombre):
            continue

        monto_menudeo = cuenta['datos']['mecanismo']['menudeo'][0]
        monto_intervencion = cuenta['datos']['mecanismo']['intervencion']

        if monto_intervencion is None and monto_menudeo is None:
            print(f'{FUNCIONES.Fore.RED}No hay monto ingresado para ningún mecanismo en la cuenta de {nombre}{FUNCIONES.Style.RESET_ALL}')
            cuentasActivas.remove(cuenta)
            continue

        compra_exitosa = False

        # Caso 1: Solo Intervención (intenta en cada horario futuro hasta que logre comprar)
        if monto_intervencion is not None and monto_menudeo is None:
            horarios = [
                (8, 20, 8, 30),   # 8:30 AM
                (8, 50, 9, 0),    # 9:00 AM
                (9, 20, 9, 30),   # 9:30 AM
            ]
            for hora_ing, min_ing, hora_compra, min_compra in horarios:
                ahora = FUNCIONES.datetime.now()
                objetivo_compra = ahora.replace(hour=hora_compra, minute=min_compra, second=0, microsecond=0)
                if ahora >= objetivo_compra:
                    print(f"{FUNCIONES.Fore.YELLOW}Horario de {hora_compra:02d}:{min_compra:02d} ya pasó, saltando al siguiente...{FUNCIONES.Style.RESET_ALL}")
                    continue

                exito = await intentar_compra(
                    cuenta, nombre, hora_ing, min_ing, hora_compra, min_compra, monto_intervencion, session_bot
                )
                if exito:
                    compra_exitosa = True
                    break

            if not compra_exitosa and cuenta in cuentasActivas:
                print(f"{FUNCIONES.Fore.YELLOW}Finalizaron todos los horarios de intervención para {nombre}.{FUNCIONES.Style.RESET_ALL}")
                cuentasActivas.remove(cuenta)

        # Caso 2: Menudeo (y opcionalmente Intervención a las 8:30)
        elif monto_menudeo is not None:
            exito_menudeo = await intentar_compra(
                cuenta, nombre, 6, 3, 6, 5, monto_menudeo, session_bot, es_menudeo=True
            )
            if exito_menudeo and monto_intervencion is None:
                compra_exitosa = True
            elif monto_intervencion is not None:
                compra_exitosa = await intentar_compra(
                    cuenta, nombre, 8, 20, 8, 30, monto_intervencion, session_bot
                )

        if compra_exitosa and cuenta in cuentasActivas:
            cuentasActivas.remove(cuenta)

    # Detener monitor al completar la ronda de la lista
    await session_bot.detener_monitor()

    if not cuentasActivas:
        print(f'{FUNCIONES.Fore.BLUE}No hay más cuentas activas, finalizando el programa...{FUNCIONES.Style.RESET_ALL}')
        return

    print(f"\n{FUNCIONES.Fore.CYAN}--- Finalizado Ciclo de Cuentas ---{FUNCIONES.Style.RESET_ALL}")
    
    # Siguiente ciclo
    await ejecutarCicloCuentas(mostrar_config=False)