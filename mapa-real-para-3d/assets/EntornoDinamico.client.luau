--!strict
--[[
	Cenario que acompanha hora, ceu, clima e modo grafico. So visual e so neste client: le o estado
	do jogo e nao muda Lighting nem clima. Coloque em StarterPlayerScripts.

	Estrutura esperada:
	Workspace.<PASTA_MAPAS>.<qualquer mapa>["<PASTA>"]
	  Acabamentos   SurfaceAppearances vidro_A, vidro_B, vidro_C (janela acesa: a textura vidro_noite
	                como cor e como mascara emissiva) e neve
	  Janelas, Telhados, Terreno, Edificios, Luminarias, DetalhesFinos...
	    MeshParts com o atributo Material (vidro_A, asfalto, telha, luminaria, fino...)
	    e, quando usam SurfaceAppearance, um filho chamado PBR
	  SpotLight e PointLight em Attachments dentro das malhas, com Enabled = false

	Como o jogo avisa (troque as funcoes clima() e o fim do arquivo se o seu usa outra coisa):
	  Workspace:SetAttribute("Clima", "Rain" | "Snow" | nil)
	  LocalPlayer:SetAttribute("GraficoBaixo", true | false)
]]

if not game:IsLoaded() then
	game.Loaded:Wait()
end

local ContentProvider = game:GetService("ContentProvider")
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local PASTA_MAPAS = "Mapas"
local PASTA = "Entorno Real"
-- SkyboxUp dos ceus noturnos do seu jogo, para acender as luzes mesmo com a hora de dia
local CEUS_ESCUROS: { string } = {}
local HORA_CEU_ESCURO = 21 -- com ceu escuro de dia, vale como se fosse esta hora
local BRILHO = 1.4 -- janela acesa
local POSTE_LIGA, POSTE_DESLIGA = 17.9, 5.9
local COR_POSTE_APAGADO = Color3.fromRGB(250, 244, 226)
local COR_POSTE_ACESO = Color3.fromRGB(255, 214, 160)

-- horario de cada tipo de janela: acende entre liga[1] e liga[2], apaga entre desliga[1] e desliga[2]
local HORARIO = {
	vidro_A = { liga = { 17.6, 18.4 }, desliga = { 28.5, 29.8 } }, -- 28.5 = 4h30 do dia seguinte
	vidro_B = { liga = { 18.1, 19.2 }, desliga = { 23.0, 26.0 } },
	vidro_C = { liga = { 19.0, 20.5 }, desliga = { 21.5, 23.0 } },
}
-- chao molhado: { reflexo, cor }
local MOLHADO: { [string]: { any } } = {
	asfalto = { 0.22, Color3.new(0.62, 0.64, 0.68) },
	calcada = { 0.1, Color3.new(0.66, 0.67, 0.7) },
	esplanada = { 0.14, Color3.new(0.66, 0.67, 0.7) },
	quintal = { 0.04, Color3.new(0.62, 0.62, 0.64) },
	grama = { 0, Color3.new(0.8, 0.82, 0.82) },
}
local BRANCO = Color3.new(1, 1, 1)

type Peca = {
	part: MeshPart,
	tipo: string,
	pbr: SurfaceAppearance?,
	material: Enum.Material,
	variante: string,
	sorte: number, -- 0 a 1, fixo por peca: espalha os horarios
}
type Entorno = {
	raiz: Instance,
	pecas: { Peca },
	luzes: { Light },
	noite: { [Peca]: SurfaceAppearance },
	neve: { [Peca]: SurfaceAppearance },
	aceso: { [Peca]: boolean },
	clima: string?,
	poste: boolean?,
	luzReal: boolean?,
	fino: boolean?,
}

local pastaMapas = Workspace:WaitForChild(PASTA_MAPAS)
local atual: Entorno? = nil
local fraco = false -- Low Graphics Mode

local function numero(id: string): string
	return id:match("%d+") or id
end
local escuros: { [string]: boolean } = {}
for _, id in CEUS_ESCUROS do
	escuros[numero(id)] = true
end

local function clima(): string?
	local tipo = Workspace:GetAttribute("Clima")
	return if tipo == "Rain" or tipo == "Snow" then tipo else nil
end

local function hora(): number
	local h = Lighting.ClockTime
	local ceu = Lighting:FindFirstChildOfClass("Sky")
	if h > 6 and h < 18 and ceu and escuros[numero(ceu.SkyboxUp)] then
		return HORA_CEU_ESCURO
	end
	return h
end

local function janelaAcesa(peca: Peca, h: number, tempo: string?): boolean
	local r = HORARIO[peca.tipo]
	local liga = r.liga[1] + (r.liga[2] - r.liga[1]) * peca.sorte
	local desliga = r.desliga[1] + (r.desliga[2] - r.desliga[1]) * peca.sorte
	local dia = if h < 12 then h + 24 else h
	if dia >= liga and dia < desliga then
		return true
	end
	-- dia de chuva e escuro: um pouco mais da metade das janelas do tipo A acende
	return tempo == "Rain" and peca.tipo == "vidro_A" and peca.sorte < 0.6
end

local function acender(e: Entorno, peca: Peca, ligar: boolean, suave: boolean)
	local luz, pbr = e.noite[peca], peca.pbr
	if not luz or not pbr then
		return
	end
	e.aceso[peca] = ligar
	local espera = if suave then math.random() * 1.2 else 0
	task.delay(espera, function()
		if atual ~= e or e.aceso[peca] ~= ligar then
			return
		end
		if ligar then
			luz.EmissiveStrength = if suave then 0.2 else BRILHO
			pbr.Parent = nil
			luz.Parent = peca.part
			if suave then
				TweenService:Create(luz, TweenInfo.new(0.6), { EmissiveStrength = BRILHO }):Play()
			end
		else
			luz.Parent = nil
			pbr.Parent = peca.part
		end
	end)
end

local function aplicarClima(e: Entorno, tempo: string?)
	for _, peca in e.pecas do
		local part, pai = peca.part, peca.part.Parent
		if not pai then
			continue
		end
		local neve = tempo == "Snow"
		if pai.Name == "Terreno" then
			local molhado = if tempo == "Rain" then MOLHADO[peca.tipo] else nil
			part.Material = if neve then Enum.Material.Snow else peca.material
			part.MaterialVariant = if neve then "" else peca.variante
			part.Reflectance = if molhado then molhado[1] else 0
			part.Color = if molhado then molhado[2] else BRANCO
		elseif e.neve[peca] and peca.pbr then
			peca.pbr.Parent = if neve then nil else part
			e.neve[peca].Parent = if neve then part else nil
		end
	end
end

local function aplicar(suave: boolean)
	local e = atual
	if not e then
		return
	end
	local h, tempo = hora(), clima()
	for peca in e.noite do
		local ligar = janelaAcesa(peca, h, tempo)
		if ligar ~= (e.aceso[peca] == true) then
			acender(e, peca, ligar, suave)
		end
	end

	local poste = h >= POSTE_LIGA or h < POSTE_DESLIGA
	if poste ~= e.poste then
		e.poste = poste
		for _, peca in e.pecas do
			if peca.tipo == "luminaria" then
				peca.part.Material = if poste then Enum.Material.Neon else Enum.Material.SmoothPlastic
				peca.part.Color = if poste then COR_POSTE_ACESO else COR_POSTE_APAGADO
			end
		end
	end
	local luzReal = poste and not fraco
	if luzReal ~= e.luzReal then
		e.luzReal = luzReal
		for _, luz in e.luzes do
			luz.Enabled = luzReal
		end
	end
	if fraco ~= e.fino then
		e.fino = fraco
		for _, peca in e.pecas do
			if peca.tipo == "fino" then
				peca.part.Transparency = if fraco then 1 else 0
			end
		end
	end
	local chave = tempo or "Limpo"
	if chave ~= e.clima then
		e.clima = chave
		aplicarClima(e, tempo)
	end
end

-- volta tudo ao estado gravado no Studio: se o mapa for clonado, a copia sai limpa
local function soltar()
	local e = atual
	atual = nil
	if not e then
		return
	end
	for peca, luz in e.noite do
		luz:Destroy()
		if peca.pbr then
			pcall(function()
				(peca.pbr :: any).Parent = peca.part
			end)
		end
	end
	aplicarClima(e, nil)
	for _, luz in e.neve do
		luz:Destroy()
	end
	for _, luz in e.luzes do
		luz.Enabled = false
	end
	for _, peca in e.pecas do
		if peca.tipo == "luminaria" then
			peca.part.Material = Enum.Material.SmoothPlastic
			peca.part.Color = COR_POSTE_APAGADO
		elseif peca.tipo == "fino" then
			peca.part.Transparency = 0
		end
	end
end

local function pegar(raiz: Instance)
	local modelos = raiz:WaitForChild("Acabamentos", 10)
	if not modelos then
		return
	end
	local e: Entorno = { raiz = raiz, pecas = {}, luzes = {}, noite = {}, neve = {}, aceso = {} }
	for _, d in raiz:GetDescendants() do
		if d:IsA("Light") then
			table.insert(e.luzes, d)
		elseif d:IsA("MeshPart") then
			local tipo = d:GetAttribute("Material") :: string
			local soma = 0
			for i = 1, #d.Name do
				soma = (soma * 31 + d.Name:byte(i)) % 9973
			end
			local peca: Peca = {
				part = d,
				tipo = tipo,
				pbr = d:FindFirstChild("PBR") :: SurfaceAppearance?,
				material = d.Material,
				variante = d.MaterialVariant,
				sorte = (soma % 101) / 100,
			}
			table.insert(e.pecas, peca)
			local modelo = modelos:FindFirstChild(tipo)
			if modelo and HORARIO[tipo] then
				e.noite[peca] = modelo:Clone() :: any
			elseif (d.Parent :: Instance).Name == "Telhados" or tipo == "concreto" then
				local neve = modelos:FindFirstChild("neve")
				if neve then
					e.neve[peca] = neve:Clone() :: any
				end
			end
		end
	end
	atual = e
	aplicar(false)
	-- carrega antes a textura da janela acesa, para nao piscar na primeira noite
	task.spawn(function()
		pcall(function()
			ContentProvider:PreloadAsync(modelos:GetChildren())
		end)
	end)
end

local function procurar()
	local achado: Instance? = nil
	for _, mapa in pastaMapas:GetChildren() do
		achado = achado or mapa:FindFirstChild(PASTA)
	end
	if atual and atual.raiz == achado then
		return
	end
	soltar()
	if achado then
		pegar(achado)
	end
end

-- a hora muda em transicao (varios avisos seguidos): junta tudo num so ajuste
local marcado = false
local function marcar()
	if marcado then
		return
	end
	marcado = true
	task.delay(0.25, function()
		marcado = false
		aplicar(true)
	end)
end

local procurando = false
local function marcarProcura()
	if procurando then
		return
	end
	procurando = true
	task.delay(0.1, function()
		procurando = false
		procurar()
	end)
end
pastaMapas.ChildAdded:Connect(marcarProcura)
pastaMapas.ChildRemoved:Connect(marcarProcura)
procurar()

Lighting:GetPropertyChangedSignal("ClockTime"):Connect(marcar)
local function ouvirCeu(objeto: Instance)
	if objeto:IsA("Sky") then
		objeto:GetPropertyChangedSignal("SkyboxUp"):Connect(marcar)
		marcar()
	end
end
Lighting.ChildAdded:Connect(ouvirCeu)
Lighting.ChildRemoved:Connect(marcar)
for _, objeto in Lighting:GetChildren() do
	ouvirCeu(objeto)
end

Workspace:GetAttributeChangedSignal("Clima"):Connect(marcar)

local jogador = Players.LocalPlayer
local function lerGrafico()
	fraco = jogador:GetAttribute("GraficoBaixo") == true
	marcar()
end
jogador:GetAttributeChangedSignal("GraficoBaixo"):Connect(lerGrafico)
lerGrafico()
