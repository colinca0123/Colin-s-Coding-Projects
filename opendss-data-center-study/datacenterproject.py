from opendssdirect import dss

dss.Command("Clear")


#Power Source
dss.Command("New Circuit.DataCenterStudy bus1=substation basekv=13.8 pu=1.0 phases=3") #A bus is a named electrical point. 
#bassekv tells that the substation end (the start of the power line) is 13.8 kV that will be supplied to the feeder#
#PU is the voltage drop from the substation end to the data center, so if pu=1 there is no voltage drop; if pu=0.95 that means 13.8*0.95 is at the start of the data center voltage. 
#phase=3 is how the electricity is supplied (an AC current electrical system that delivers power using three sperate voltage waves spaced 120 degress apart) 
# 3 phase voltage is how power is transmitted




#Add feeder line
dss.Command("New Line.Feeder bus1=substation bus2=customer phases=3 length=5 units=km r1=0.30 x1=0.35")
#New Line.Feeder: Creates a new line named feeder
#bus1 and bus2 gives the line its two endpoints
#phase 3, lenght, and unit: makes a three phase line that is 5 km. 
#r1 is the resistance (like friction in a pipe): Electrical energy turns into heat in the wire; also contributes to voltage drop
#x1 is reactance: It is specifically a inductive reactance (Current lags behind the voltage) which are typically coils


#add 1 MW of existing demand (This is the homes and businesses)
dss.Command("New Load.Existing bus1=customer phases=3 conn=wye kv=13.8 kW=1000 pf=0.95 model=1")
#new load.Existing creates something that draws power and names it existing
#bus1 connects that load to teh customer 
#conn=wye: This is a type of wiring typically transformers are in wye wiring
#kv=13.8 is the load designed for 13.8 kV between phase wiring
#kW=1000: says the existing customer needs 1 MW of energy
#pf=0.95: power factor is 0.95
#model=1: Tells openDSS to keep the power demand constant over its normal voltage range. 



#add the 3 MW Datacenter
dss.Command("New Load.DataCenter bus1=customer phases=3 conn=wye kv=13.8 kW=3000 pf=0.98 model=1")

#calcalate

dss.Command("Set VoltageBases=[13.8]")
dss.Command("CalcVoltageBases") #assignes reference voltage to the busses (at the end of substantion and at the datacenter)

dss.Solution.Solve() #tells OpenDSS to calcualte the electrical conditions 
print("Power Flow converged",dss.Solution.Converged()) #finds whether the solver converged/found a solution for this model
dss.Circuit.SetActiveBus("customer") #sets the active bus as customer which relates to hte preceding code
readings=dss.Bus.puVmagAngle()
#dss.Bus refers to the selected bus which is the customer or location
#at the location (the customer) it evaluates the voltage magntudew in per unit and the angle (where AC wave is in its cycle)
#since it is 3 phases it has 6 units: A voltage and A angle, B voltage and B angle, C voltage and C angle
customer_voltage_pu=readings[0]
#this gives the voltage of A and since model spreads voltage evenly voltage of A, B, and C is around same
print("Customer voltage (pu)", customer_voltage_pu)

#How much current feeder carries 
dss.Circuit.SetActiveElement("Line.Feeder")
readings1=dss.CktElement.CurrentsMagAng() #currentmagang works like voltage reading from before but this time in amps
feeder_current_a=readings1[0:-1:2] #list [start: stop: end]
max_current_a=max(feeder_current_a)

line_rating_a = 200  # Assumed rating for this example feeder
loading_percent = 100 * max_current_a / line_rating_a

print(f"Highest feeder current: {max_current_a:.1f} A")
print(f"Feeder loading: {loading_percent:.1f}%")

if max_current_a <= line_rating_a:
    print("Feeder current check: PASS")
else:
    print("Feeder current check: FAIL")



data_center_kw=0 #Run the baseline first and then change to 3000
