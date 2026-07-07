# Cheap Tour calculator
#### Video Demo:  <https://youtu.be/dtxbsq-DFP8>
#### Description:

For my CS50 Introduction to Computer Science final project, I built a Cheap Tour tank calculator in Python. The calculator was designed to calculate at which
gas station on or near your route you can fill up your tank the cheapest. Most of the time, the gas stations directly on your route (especially on the
highway) aren't the cheapest stations. By taking a (small) detour, you can in some cases save a considerable amount of money. Because I always check the gas
prices before I choose where to fill up my tank, and calculate which gas station can actually save me money once you subtract the detour, I thought it would
be handy to build a calculator myself.

During the building process, I stumbled across more than a few challenges. Building an API request was totally new to me, but I managed to use the user's
license plate to search for the vehicle's data (fuel consumption, fuel type and car brand) from an open source database by the RDW (Dutch vehicle registration). I also aded an statement that eliminates electric-and hydrogen-powered cars. This MVP also doensn't support hybrid cars yet.
This data then had to be transformed into the right form to be able to use it in the calculation. After that, I had to find a way to transform the departure
and arrival location into a geolocation. For that I was able to use an open source route website. For the actual gas prices, at first I found an open source
website too. But unfortunately, during the building process that particular website went offline, so I had to come up with another solution. I created (by
using AI) a JSON mockup database which holds the name, location, latitude and longitude and gas prices.

Because I wanted the output of the calculator to be user friendly, I wanted to give back the savings and more route and vehicle information. To make a
realistic calculation I had to decide which gas stations were and weren't included. To prevent the program from getting slow by searching every single gas
station on each calculation, I set a detour range based on 4% of the tank capacity. The program compares the prices of all gas stations within that detour
range and keeps track of the cheapest one it finds. In the output, the program gives back the vehicle and trip data, as well as the detour, gas price and
savings if you fill up your tank at the chosen station.

Unfortunately, this MVP still has a few points that could be optimized. The program is not yet advanced enough to collect real-time prices from every gas
station, and it only works for vehicles registered in the Netherlands. Vehiles that run on fuel types other than benzine, disel or LPG aren't supported yet.
During the querying for the user's information, the program stops completely if the user enters data that doesn't match the database, and the constraints on that input are also pretty basic. The user also has to decide for themselves whether the tank isn't too empty to drive to the chosen gas station. The detour distance to and from a gas station is calculated using a straight-line (geodesic) distance rather than an actual driving distance, so in practice the real detour could be slightly longer or shorter than what the program shows.
The program also only shows the single cheapest station, without ranking or alternatives, and the 4% detour margin is fixed in the code rather than something the user  can adjust. Right now the program loops through every station in fuel_stations.json on each run, which is fine for a small mock dataset, but wouldn't scale well to a database with thousands of stations. A future version could first filter stations by a rough geographic bounding box, or move the data into a proper database with spatial indexing, before running the detour calculation.

## Files
cheap_tour_calculator.py — the main script that runs the calculator: asks for user input, calls the RDW and route APIs, runs the savings calculation and prints the result.
fuel_stations.json — mock dataset of gas stations (name, city, coordinates and prices per fuel type), used because the original live pricing website I planned to use went offline during development.
.env — holds your own ORS_API_KEY for the route service (see Setup below). This file is not included in the repository.


## Setup
This project needs an API key from OpenRouteService to calculate routes. Create a free account, generate a key, and store it
in a .env file in the project folder like this:

ORS_API_KEY=your_key_here

Never commit your .env file or share your API key publicly — anyone with your key can make requests under your account and use up your free quota. Add
.env to your .gitignore file so it never accidentally ends up on GitHub.

I learned a lot during the designing and building process of this calculator, even though this version still has a lot of points that could be optimized.
Thank you for your time and interest, this was CS50!
